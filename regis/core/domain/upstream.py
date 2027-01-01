"""Find the upstream project of a mirrored image (#991).

Most images judged in a registry pipeline are copies: an importer pulls them
from a public registry and pushes them to an internal one. The project
analyzers (``popularity``, ``freshness``, ``versioning``) judge the upstream
project, so they must read the upstream repository, not the mirror.

The upstream is never guessed and never taken from the image itself. It comes
from, in this order:

1. ``--meta upstream`` (the operator's word);
2. the source in knock's lineage attestation on the analyzed digest, verified
   for the same signers as the declarations attestation (ADR local/0023): the
   ``source`` dependency of a SLSA provenance whose build type is knock's
   (:data:`KNOCK_TRANSFORM_BUILD_TYPE`) for a rebuild, the ``upstream`` of a
   SLSA dependency ingestion statement (:data:`DEPENDENCY_PREDICATE_TYPE`) for a
   copy (knock ADR 0069). knock computes it
   when it copies or rebuilds an image, so it is a fact, not a claim.

Without either, the analyzers keep reading the analyzed repository.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from regis.core.domain.errors import RegistryError, ToolError
from regis.core.domain.telemetry import report_error
from regis.core.model.image_reference import ImageReference
from regis.core.ports.image_inspector import ImageInspector
from regis.core.ports.tool_runner import ToolRunner

#: SLSA Provenance v1: knock signs a rebuild's lineage in it.
PROVENANCE_PREDICATE_TYPE = "https://slsa.dev/provenance/v1"
#: knock's build type: only such a provenance names a knock source.
KNOCK_TRANSFORM_BUILD_TYPE = "https://knock.dev/buildtypes/transform/v1"
#: SLSA Dependency Ingestion Provenance (working draft): knock signs a copy in it,
#: since a copy is not a build.
DEPENDENCY_PREDICATE_TYPE = "https://slsa.dev/dependency/v1"
#: The predicate types read, in this order.
LINEAGE_PREDICATE_TYPES = (PROVENANCE_PREDICATE_TYPE, DEPENDENCY_PREDICATE_TYPE)

#: Every host name Docker Hub answers to; an upstream on one of them is ``docker.io``.
DOCKER_HUB_HOSTS = frozenset({"docker.io", "index.docker.io", "registry-1.docker.io"})

#: Path components of a repository name (OCI distribution spec).
_COMPONENT = re.compile(r"^[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*$")
_HOST = re.compile(r"^[A-Za-z0-9.-]+(?::[0-9]+)?$")

_OLDEST = datetime.min.replace(tzinfo=timezone.utc)

#: Builds an inspector for another repository than the analyzed one.
InspectorFactory = Callable[[ImageReference], ImageInspector]


def parse_upstream(reference: str) -> ImageReference | None:
    """Parse an upstream reference such as ``docker.io/library/redis``.

    A tag or digest is dropped: only the repository is the project. A name
    without a registry is on Docker Hub, and a single Docker Hub component is
    under ``library/``, as ``docker pull`` reads it. None when malformed.
    """
    ref = reference.strip().split("@", 1)[0]
    last_slash = ref.rfind("/")
    colon = ref.rfind(":")
    if colon > last_slash:
        ref = ref[:colon]
    parts = ref.split("/")
    if len(parts) > 1 and (
        "." in parts[0] or ":" in parts[0] or parts[0] == "localhost"
    ):
        registry, path = parts[0], parts[1:]
    else:
        registry, path = "docker.io", parts
    if not _HOST.match(registry) or not all(_COMPONENT.match(p) for p in path):
        return None
    if registry.lower() in DOCKER_HUB_HOSTS:
        registry = "docker.io"
        if len(path) == 1:
            path = ["library", *path]
    return ImageReference(registry=registry, repository="/".join(path), tag="latest")


@dataclass(frozen=True)
class Upstream:
    """The upstream repository of the analyzed image, where it comes from, and gaps."""

    #: The upstream repository (tag ``latest``); None when no upstream is known.
    image: ImageReference | None = None
    #: The upstream digest the copy or rebuild derived from, when attested.
    digest: str | None = None
    #: ``meta`` or ``attestation``; None when no upstream is known.
    source: str | None = None
    #: Why an upstream could not be read; the analyzer then reads the image.
    gaps: tuple[str, ...] = ()

    @property
    def reference(self) -> str | None:
        """Return ``registry/repository``, or None."""
        if self.image is None:
            return None
        return f"{self.image.registry}/{self.image.repository}"

    @property
    def on_docker_hub(self) -> bool:
        """Say whether the upstream is a Docker Hub repository."""
        return self.image is not None and self.image.registry == "docker.io"

    def fields(self) -> dict[str, Any]:
        """Return the report fields that say which upstream an analyzer read.

        Empty when there is nothing to say, so reports without an upstream are
        unchanged.
        """
        out: dict[str, Any] = {}
        if self.image is not None:
            out["upstream"] = self.reference
            out["upstream_source"] = self.source
            if self.digest:
                out["upstream_digest"] = self.digest
        if self.gaps:
            out["upstream_gaps"] = list(self.gaps)
        return out


def _moment(value: Any) -> datetime:
    if not isinstance(value, str):
        return _OLDEST
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return _OLDEST
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class _Lineage:
    """The source one lineage statement names, and when knock placed the image."""

    source: Any
    digest: Any
    moment: datetime


def _digest(value: Any) -> str | None:
    """``{"sha256": "abc"}`` -> ``sha256:abc`` (the in-toto digest shape)."""
    if not isinstance(value, Mapping):
        return None
    for algo in ("sha256", *sorted(value)):
        hexa = value.get(algo)
        if isinstance(hexa, str) and hexa:
            return f"{algo}:{hexa}"
    return None


def _strip_oci(uri: Any) -> Any:
    if isinstance(uri, str) and uri.startswith("oci://"):
        return uri[len("oci://") :]
    return uri


def _ingested(predicate: Mapping[str, Any]) -> _Lineage:
    """Read ``upstream`` of a dependency ingestion statement: ``<registry>/<name>``."""
    upstream = predicate.get("upstream")
    ingestion = predicate.get("ingestion")
    moment = _moment(
        ingestion.get("timestamp") if isinstance(ingestion, Mapping) else None
    )
    if not isinstance(upstream, Mapping):
        return _Lineage(None, None, moment)
    registry, name = _strip_oci(upstream.get("registry")), upstream.get("name")
    source = (
        f"{registry.rstrip('/')}/{name}"
        if isinstance(registry, str) and isinstance(name, str)
        else None
    )
    return _Lineage(source, _digest(upstream.get("digest")), moment)


def _lineage(statement: Mapping[str, Any]) -> _Lineage | None:
    """Read the source of a knock provenance or ingestion statement; None for another one."""
    predicate = statement.get("predicate")
    if not isinstance(predicate, Mapping):
        return None
    if statement.get("predicateType") == DEPENDENCY_PREDICATE_TYPE:
        return _ingested(predicate)
    build = predicate.get("buildDefinition")
    if (
        not isinstance(build, Mapping)
        or build.get("buildType") != KNOCK_TRANSFORM_BUILD_TYPE
    ):
        return None  # another builder's provenance names no knock source
    run = predicate.get("runDetails")
    metadata = run.get("metadata") if isinstance(run, Mapping) else None
    moment = _moment(
        metadata.get("startedOn") if isinstance(metadata, Mapping) else None
    )
    dependencies = build.get("resolvedDependencies")
    for dep in dependencies if isinstance(dependencies, list) else []:
        if isinstance(dep, Mapping) and dep.get("name") == "source":
            return _Lineage(
                _strip_oci(dep.get("uri")), _digest(dep.get("digest")), moment
            )
    return _Lineage(None, None, moment)


def _from_attestation(
    image: ImageReference, inspector: ImageInspector, tools: ToolRunner
) -> Upstream:
    try:
        subject = (
            image.tag
            if image.tag.startswith("sha256:")
            else inspector.get_digest(image.tag)
        )
    except RegistryError as exc:
        return Upstream(gaps=(f"subject digest lookup failed: {exc}",))
    if not subject:
        return Upstream(gaps=("registry returned no digest for the reference",))
    target = ImageReference(
        registry=image.registry, repository=image.repository, tag=subject
    )
    statements: list[dict[str, Any]] = []
    gaps: tuple[str, ...] = ()
    for predicate_type in LINEAGE_PREDICATE_TYPES:
        try:
            verified, failures = tools.verified_attestations(target, predicate_type)
        except ToolError as exc:
            report_error(exc)
            gaps = (*gaps, f"lineage attestation verification failed: {exc}")
            continue
        statements.extend(verified)
        gaps = (
            *gaps,
            *(f"lineage attestation verification failed: {f}" for f in failures),
        )
    lineages = [line for s in statements if (line := _lineage(s)) is not None]
    if not lineages:
        return Upstream(gaps=gaps)
    latest = sorted(lineages, key=lambda line: line.moment)[-1]
    parsed = parse_upstream(latest.source) if isinstance(latest.source, str) else None
    if parsed is None:
        return Upstream(
            gaps=(
                *gaps,
                f"lineage attestation has no usable source: {latest.source!r}",
            )
        )
    return Upstream(
        image=parsed,
        digest=latest.digest
        if isinstance(latest.digest, str) and latest.digest
        else None,
        source="attestation",
        gaps=gaps,
    )


def resolve_upstream(
    image: ImageReference,
    inspector: ImageInspector,
    tools: ToolRunner,
    metadata: Mapping[str, Any],
) -> Upstream:
    """Return the upstream of *image*: ``--meta upstream``, else the attestation.

    Never raises: a failure is a gap, and the analyzer falls back on the image.
    """
    declared = metadata.get("upstream")
    if declared is not None:
        parsed = parse_upstream(declared) if isinstance(declared, str) else None
        if parsed is not None:
            return Upstream(image=parsed, source="meta")
        found = _from_attestation(image, inspector, tools)
        return Upstream(
            image=found.image,
            digest=found.digest,
            source=found.source,
            gaps=(f"--meta upstream is not a repository: {declared!r}", *found.gaps),
        )
    return _from_attestation(image, inspector, tools)


@dataclass
class UpstreamLookup:
    """Resolve the upstream once per run, on first use, for every analyzer.

    Only the project analyzers ask, so a run without them verifies nothing.
    Thread-safe: analyzers run in a pool.
    """

    image: ImageReference
    inspector: ImageInspector
    tools: ToolRunner
    metadata: Mapping[str, Any] = field(default_factory=dict)
    inspector_factory: InspectorFactory | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _upstream: Upstream | None = field(default=None, repr=False)
    _inspector: ImageInspector | None = field(default=None, repr=False)

    def upstream(self) -> Upstream:
        """Return the upstream, resolving it on the first call."""
        with self._lock:
            if self._upstream is None:
                self._upstream = resolve_upstream(
                    self.image, self.inspector, self.tools, self.metadata
                )
            return self._upstream

    def upstream_inspector(self) -> ImageInspector | None:
        """Return an inspector on the upstream repository, or None without one."""
        found = self.upstream()
        if found.image is None or self.inspector_factory is None:
            return None
        with self._lock:
            if self._inspector is None:
                self._inspector = self.inspector_factory(found.image)
            return self._inspector
