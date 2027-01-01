"""Apply OpenVEX statements to the ``cve`` findings (#1000).

A team that knows a vulnerability does not affect its image says so in an
OpenVEX document (https://github.com/openvex/spec): for a product and a
vulnerability, a status and, for ``not_affected``, a justification. regis takes
the operator's word only (ADR local/0023):

* ``file``: a document given with ``regis analyze --vex FILE``;
* ``attestation``: an in-toto attestation of :data:`PREDICATE_TYPE` on the
  analyzed digest that cosign verified for a signer the operator trusts, the
  signers of the declarations attestation. An attestation no trusted signer
  verified is not used, and the result says why in its gaps.

A finding whose latest applicable statement is ``not_affected`` or ``fixed`` is
set aside, never dropped: the report lists it with the statement and its source.
``affected`` and ``under_investigation`` keep the finding and annotate it.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import unquote

from regis.core.domain.errors import RegistryError, ToolError
from regis.core.domain.telemetry import report_error
from regis.core.model.image_reference import ImageReference
from regis.core.ports.image_inspector import ImageInspector
from regis.core.ports.tool_runner import ToolRunner

#: The predicate type ``cosign attest --type openvex`` writes.
PREDICATE_TYPE = "https://openvex.dev/ns"
#: Statuses that set a finding aside.
SUPPRESSING = frozenset({"not_affected", "fixed"})
STATUSES = frozenset({"not_affected", "affected", "fixed", "under_investigation"})

_DOCKER_HUB = ("docker.io", "index.docker.io", "registry-1.docker.io")
_EPOCH = datetime.min.replace(tzinfo=timezone.utc)


class VexError(ValueError):
    """A document is not an OpenVEX document."""


@dataclass(frozen=True)
class VexDocument:
    """One OpenVEX document and where regis got it."""

    #: ``file`` or ``attestation``.
    source: str
    #: The file path, or the attested digest.
    origin: str
    body: Mapping[str, Any]

    @property
    def id(self) -> str:
        return str(self.body.get("@id") or "")

    @property
    def digest(self) -> str:
        canonical = json.dumps(self.body, sort_keys=True, separators=(",", ":"))
        return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def describe(self) -> dict[str, str]:
        """What the report keeps about the document."""
        entry = {"source": self.source, "origin": self.origin, "digest": self.digest}
        if self.id:
            entry["id"] = self.id
        return entry


def check_document(body: Any) -> None:
    """Raise :class:`VexError` unless *body* has the shape of an OpenVEX document."""
    if not isinstance(body, Mapping):
        raise VexError("an OpenVEX document is a JSON object")
    context = body.get("@context")
    if not isinstance(context, str) or not context.startswith(PREDICATE_TYPE):
        raise VexError(f"@context is not an OpenVEX context ({PREDICATE_TYPE}…)")
    statements = body.get("statements")
    if not isinstance(statements, list):
        raise VexError("statements is not a list")
    for i, statement in enumerate(statements):
        if not isinstance(statement, Mapping):
            raise VexError(f"statements[{i}] is not an object")
        if statement.get("status") not in STATUSES:
            raise VexError(
                f"statements[{i}].status is not one of {', '.join(sorted(STATUSES))}"
            )
        if not _vulnerability_ids(statement):
            raise VexError(f"statements[{i}] names no vulnerability")


# ---------------------------------------------------------------------- purl


@dataclass(frozen=True)
class Purl:
    """The parts of a package URL regis compares (qualifiers only for ``oci``)."""

    type: str
    namespace: str
    name: str
    version: str
    qualifiers: Mapping[str, str] = field(default_factory=dict)


def parse_purl(text: Any) -> Purl | None:
    """Parse ``pkg:type/namespace/name@version?qualifiers``; ``None`` if it is not one."""
    if not isinstance(text, str) or not text.startswith("pkg:"):
        return None
    rest = text[4:].split("#", 1)[0]
    rest, _, query = rest.partition("?")
    qualifiers = {}
    for pair in query.split("&") if query else []:
        key, _, value = pair.partition("=")
        qualifiers[key.lower()] = unquote(value)
    path, _, version = rest.rpartition("@") if "@" in rest else (rest, "", "")
    parts = [unquote(p) for p in path.strip("/").split("/") if p]
    if len(parts) < 2:
        return None
    return Purl(
        type=parts[0].lower(),
        namespace="/".join(parts[1:-1]),
        name=parts[-1],
        version=unquote(version),
        qualifiers=qualifiers,
    )


def _repository_key(text: str) -> str:
    """``registry/repository`` in one spelling: Docker Hub aliases and ``library/``."""
    text = text.lower().removeprefix("https://").removeprefix("http://").strip("/")
    host, _, path = text.partition("/")
    if host in _DOCKER_HUB:
        host = "docker.io"
        if path and "/" not in path:
            path = f"library/{path}"
    return f"{host}/{path}"


@dataclass(frozen=True)
class Image:
    """The analyzed image, as an OpenVEX ``oci`` product names it."""

    registry: str
    repository: str
    #: ``sha256:…``; empty when the registry gave none.
    digest: str = ""

    def is_named_by(self, purl: Purl) -> bool:
        """Whether an ``oci`` purl names this image (any tag, or this digest)."""
        if purl.name.lower() != self.repository.rsplit("/", 1)[-1].lower():
            return False
        url = purl.qualifiers.get("repository_url")
        if url and _repository_key(url) != _repository_key(
            f"{self.registry}/{self.repository}"
        ):
            return False
        return not purl.version or purl.version == self.digest


def _same_package(component: Purl, package: Purl) -> bool:
    """A subcomponent without a version names every version of the package."""
    if (component.type, component.namespace.lower(), component.name.lower()) != (
        package.type,
        package.namespace.lower(),
        package.name.lower(),
    ):
        return False
    return not component.version or component.version == package.version


# ---------------------------------------------------------------------- statements


def _ids_of(item: Any) -> list[str]:
    """Identifiers of a product or subcomponent: ``@id`` and ``identifiers.purl``."""
    if isinstance(item, str):
        return [item]
    if not isinstance(item, Mapping):
        return []
    ids = [item.get("@id")]
    identifiers = item.get("identifiers")
    if isinstance(identifiers, Mapping):
        ids.append(identifiers.get("purl"))
    return [i for i in ids if isinstance(i, str) and i]


def _vulnerability_ids(statement: Mapping[str, Any]) -> set[str]:
    vulnerability = statement.get("vulnerability")
    if isinstance(vulnerability, str):
        return {vulnerability.upper()}
    if not isinstance(vulnerability, Mapping):
        return set()
    ids = [vulnerability.get("name"), vulnerability.get("@id")]
    ids += list(vulnerability.get("aliases") or [])
    return {i.upper() for i in ids if isinstance(i, str) and i}


def _moment(value: Any) -> datetime:
    if not isinstance(value, str):
        return _EPOCH
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return _EPOCH
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class Statement:
    """One OpenVEX statement, with what the report keeps of it."""

    document: VexDocument
    index: int
    status: str
    vulnerabilities: frozenset[str]
    #: ``(product purl, subcomponent purls)``; no subcomponent names the product itself.
    products: tuple[tuple[Purl, tuple[Purl, ...]], ...]
    timestamp: str
    justification: str = ""
    impact: str = ""
    action: str = ""

    @property
    def moment(self) -> datetime:
        return _moment(self.timestamp)

    def applies_to(
        self, image: Image, ids: Iterable[str], package: Purl | None
    ) -> bool:
        """Whether this statement speaks of one of *ids* on *package* in *image*."""
        if not self.vulnerabilities & {i.upper() for i in ids}:
            return False
        for product, subcomponents in self.products:
            if product.type == "oci":
                if not image.is_named_by(product):
                    continue
                if not subcomponents:
                    return True
                if package and any(_same_package(s, package) for s in subcomponents):
                    return True
            elif package and _same_package(product, package):
                # A package as the product: every image that ships it.
                return True
        return False

    def fields(self) -> dict[str, str]:
        """The ``Vex*`` fields of a finding this statement decides."""
        out = {
            "VexStatus": self.status,
            "VexSource": self.document.source,
            "VexDocument": self.document.id or self.document.origin,
        }
        optional = {
            "VexJustification": self.justification,
            "VexImpact": self.impact,
            "VexAction": self.action,
            "VexTimestamp": self.timestamp,
            "VexAuthor": str(self.document.body.get("author") or ""),
        }
        out.update({k: v for k, v in optional.items() if v})
        return out


def _products(
    statement: Mapping[str, Any],
) -> tuple[tuple[Purl, tuple[Purl, ...]], ...]:
    # OpenVEX 0.0.x lists subcomponents next to the products, 0.2 inside each.
    shared = statement.get("subcomponents") or []
    products = []
    for product in statement.get("products") or []:
        purl = next(filter(None, map(parse_purl, _ids_of(product))), None)
        if purl is None:
            continue
        own = product.get("subcomponents") if isinstance(product, Mapping) else None
        subs = [
            p
            for item in (own or shared)
            if (p := next(filter(None, map(parse_purl, _ids_of(item))), None))
        ]
        products.append((purl, tuple(subs)))
    return tuple(products)


def statements_of(document: VexDocument) -> list[Statement]:
    """The statements of a checked document (:func:`check_document`)."""
    out = []
    default_time = document.body.get("last_updated") or document.body.get("timestamp")
    for i, raw in enumerate(document.body.get("statements") or []):
        out.append(
            Statement(
                document=document,
                index=i,
                status=str(raw.get("status")),
                vulnerabilities=frozenset(_vulnerability_ids(raw)),
                products=_products(raw),
                timestamp=str(
                    raw.get("last_updated")
                    or raw.get("timestamp")
                    or default_time
                    or ""
                ),
                justification=str(raw.get("justification") or ""),
                impact=str(raw.get("impact_statement") or ""),
                action=str(raw.get("action_statement") or ""),
            )
        )
    return out


def decide(
    statements: Iterable[Statement],
    image: Image,
    ids: Iterable[str],
    package: Purl | None,
) -> Statement | None:
    """The statement that decides a finding: the latest that applies, the last on a tie."""
    wanted = list(ids)
    best: Statement | None = None
    for statement in statements:
        if statement.applies_to(image, wanted, package) and (
            best is None or statement.moment >= best.moment
        ):
            best = statement
    return best


# ---------------------------------------------------------------------- attestations


@dataclass(frozen=True)
class AttestedVex:
    """The OpenVEX documents attested on the analyzed digest, and why some are not."""

    digest: str = ""
    documents: tuple[VexDocument, ...] = ()
    gaps: tuple[str, ...] = ()


def attested_documents(
    image: ImageReference, inspector: ImageInspector, tools: ToolRunner
) -> AttestedVex:
    """Return the OpenVEX attestations a trusted signer verified on *image*'s digest.

    Never raises: a lookup or verification failure is a gap, as for the
    declarations attestation (ADR local/0023).
    """
    try:
        digest = (
            image.tag
            if image.tag.startswith("sha256:")
            else inspector.get_digest(image.tag)
        )
    except RegistryError as exc:
        return AttestedVex(gaps=(f"subject digest lookup failed: {exc}",))
    if not digest:
        return AttestedVex(gaps=("registry returned no digest for the reference",))
    target = ImageReference(
        registry=image.registry, repository=image.repository, tag=digest
    )
    try:
        statements, gaps = tools.verified_attestations(target, PREDICATE_TYPE)
    except ToolError as exc:
        report_error(exc)
        return AttestedVex(
            digest, gaps=(f"OpenVEX attestation verification failed: {exc}",)
        )
    documents = []
    problems = list(gaps)
    for statement in statements:
        body = statement.get("predicate")
        try:
            check_document(body)
        except VexError as exc:
            problems.append(f"OpenVEX attestation ignored: {exc}")
            continue
        documents.append(VexDocument("attestation", digest, body))  # type: ignore[arg-type]
    return AttestedVex(digest, tuple(documents), tuple(problems))
