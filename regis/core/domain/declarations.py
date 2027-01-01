"""Read the operator's declarations from a signed attestation (ADR local/0023).

An analyzer input counts as the operator's only when it comes from ``--meta`` or
from an in-toto attestation of :data:`PREDICATE_TYPE`, attached to the analyzed
digest, that cosign verified for a signer the operator configures: an
identity (keyless) or a public key (``REGIS_DECLARATIONS_PUBLIC_KEYS``). A manifest
annotation or a config label is the producer's word, whatever its position.

The predicate has the shape of the ``--meta`` analyzer inputs::

    {"analyzers": {"endoflife": {"product": "nodejs", "version": "22"}},
     "attested_at": "2026-12-18T10:00:00Z"}

The predicate is validated against the published schema
``regis/schemas/predicate/declarations-v1.schema.json``: one that does not match,
or whose ``attested_at`` has no UTC offset, is ignored and reported as a gap.
When several valid attestations exist, the one with the latest ``attested_at`` wins.
"""

from __future__ import annotations

import functools
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from importlib import resources
from typing import Any

import jsonschema

from regis.core.domain.errors import RegistryError, ToolError
from regis.core.domain.telemetry import report_error
from regis.core.model.image_reference import ImageReference
from regis.core.ports.image_inspector import ImageInspector
from regis.core.ports.tool_runner import ToolRunner

PREDICATE_TYPE = "https://regis.dev/predicate/declarations/v1"
#: The predicate's published contract, relative to ``regis.schemas``.
SCHEMA_FILE = "predicate/declarations-v1.schema.json"


@dataclass(frozen=True)
class OperatorDeclarations:
    """The analyzer inputs of the verified declarations attestation, and why none may be."""

    analyzers: Mapping[str, Any] = field(default_factory=dict)
    #: Why the attestation could not be read; empty when it was, or when there is none.
    gaps: tuple[str, ...] = ()

    def inputs(self, analyzer: str) -> Mapping[str, Any]:
        """Return what the attestation declares under ``analyzers.<analyzer>``."""
        return self.analyzers.get(analyzer, {})


@functools.cache
def _validator() -> jsonschema.Draft202012Validator:
    text = (
        resources.files("regis.schemas")
        .joinpath(SCHEMA_FILE)
        .read_text(encoding="utf-8")
    )
    return jsonschema.Draft202012Validator(json.loads(text))


def _attested_at(value: str) -> datetime:
    """Parse ``attested_at``; the schema cannot, ``format`` being an annotation here."""
    moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if moment.tzinfo is None:
        raise ValueError(f"attested_at {value!r} has no UTC offset")
    return moment


def latest_predicate(
    statements: list[dict[str, Any]],
) -> tuple[Mapping[str, Any], tuple[str, ...]]:
    """Return the predicate with the latest ``attested_at`` (the last listed on a tie),
    and why each predicate that does not match the published schema was ignored."""
    dated: list[tuple[datetime, Mapping[str, Any]]] = []
    gaps: list[str] = []
    for statement in statements:
        predicate: Any = statement.get("predicate")
        error = jsonschema.exceptions.best_match(_validator().iter_errors(predicate))
        try:
            if error is not None:
                raise ValueError(_where(error) + error.message)
            dated.append((_attested_at(predicate["attested_at"]), predicate))
        except ValueError as exc:
            gaps.append(f"declarations predicate ignored: {exc}")
    if not dated:
        return {}, tuple(gaps)
    return sorted(dated, key=lambda d: d[0])[-1][1], tuple(gaps)


def _where(error: jsonschema.ValidationError) -> str:
    path = ".".join(str(p) for p in error.absolute_path)
    return f"{path}: " if path else ""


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
        report_error(exc)
        return OperatorDeclarations(
            gaps=(f"declarations attestation verification failed: {exc}",)
        )
    predicate, ignored = latest_predicate(statements)
    return OperatorDeclarations(
        analyzers=predicate.get("analyzers", {}),
        gaps=tuple(f"declarations attestation verification failed: {g}" for g in gaps)
        + ignored,
    )
