"""Read the operator's declarations from a signed attestation (ADR local/0023).

An analyzer input counts as the operator's only when it comes from ``--meta`` or
from an in-toto attestation of :data:`PREDICATE_TYPE`, attached to the analyzed
digest, that cosign verified for a signer the operator configures: an
identity (keyless) or a public key (``REGIS_DECLARATIONS_PUBLIC_KEYS``). A manifest
annotation or a config label is the producer's word, whatever its position.

The predicate has the shape of the ``--meta`` analyzer inputs::

    {"analyzers": {"endoflife": {"product": "nodejs", "version": "22"}},
     "attested_at": "2026-12-18T10:00:00Z"}

When several verified attestations exist, the one with the latest
``attested_at`` wins; one without it counts as the oldest.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from regis.core.domain.errors import RegistryError, ToolError
from regis.core.model.image_reference import ImageReference
from regis.core.ports.image_inspector import ImageInspector
from regis.core.ports.tool_runner import ToolRunner

PREDICATE_TYPE = "https://regis.dev/predicate/declarations/v1"

_OLDEST = datetime.min.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class OperatorDeclarations:
    """The analyzer inputs of the verified declarations attestation, and why none may be."""

    analyzers: Mapping[str, Any] = field(default_factory=dict)
    #: Why the attestation could not be read; empty when it was, or when there is none.
    gaps: tuple[str, ...] = ()

    def inputs(self, analyzer: str) -> Mapping[str, Any]:
        """Return what the attestation declares under ``analyzers.<analyzer>``."""
        values = self.analyzers.get(analyzer)
        return values if isinstance(values, Mapping) else {}


def _attested_at(predicate: Mapping[str, Any]) -> datetime:
    value = predicate.get("attested_at")
    if not isinstance(value, str):
        return _OLDEST
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return _OLDEST
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def latest_predicate(statements: list[dict[str, Any]]) -> Mapping[str, Any]:
    """Return the predicate with the latest ``attested_at``; the last listed on a tie."""
    predicates = [
        s["predicate"] for s in statements if isinstance(s.get("predicate"), Mapping)
    ]
    if not predicates:
        return {}
    return sorted(predicates, key=_attested_at)[-1]


def operator_declarations(
    image: ImageReference, inspector: ImageInspector, tools: ToolRunner
) -> OperatorDeclarations:
    """Return the operator's declarations for the digest *image* resolves to.

    Empty when no signer is configured or no attestation verifies. A lookup or
    verification failure is a gap, never an exception: the analyzer then falls
    back on the image's own declarations and says why.
    """
    try:
        subject = (
            image.tag
            if image.tag.startswith("sha256:")
            else inspector.get_digest(image.tag)
        )
    except RegistryError as exc:
        return OperatorDeclarations(gaps=(f"subject digest lookup failed: {exc}",))
    if not subject:
        return OperatorDeclarations(
            gaps=("registry returned no digest for the reference",)
        )
    target = ImageReference(
        registry=image.registry, repository=image.repository, tag=subject
    )
    try:
        statements, gaps = tools.verified_attestations(target, PREDICATE_TYPE)
    except ToolError as exc:
        return OperatorDeclarations(
            gaps=(f"declarations attestation verification failed: {exc}",)
        )
    analyzers = latest_predicate(statements).get("analyzers")
    return OperatorDeclarations(
        analyzers=analyzers if isinstance(analyzers, Mapping) else {},
        gaps=tuple(f"declarations attestation verification failed: {g}" for g in gaps),
    )
