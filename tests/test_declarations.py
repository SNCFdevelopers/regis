"""Operator declarations read from a verified attestation (ADR local/0023)."""

from __future__ import annotations

from regis.core.domain.declarations import (
    PREDICATE_TYPE,
    latest_predicate,
    operator_declarations,
)
from regis.core.domain.errors import RegistryError
from regis.core.model.image_reference import ImageReference
from tests.fakes import FakeImageInspector, FakeToolRunner

IMAGE = ImageReference(registry="ghcr.io", repository="o/r", tag="1.0")


def _statement(predicate: object) -> dict:
    return {"predicateType": PREDICATE_TYPE, "predicate": predicate}


class _Recorder(FakeToolRunner):
    def __init__(self) -> None:
        super().__init__()
        self.seen: list[tuple[ImageReference, str]] = []

    def verified_attestations(self, image, predicate_type):
        self.seen.append((image, predicate_type))
        return [_statement({"analyzers": {"endoflife": {"product": "go"}}})], []


def test_reads_the_digest_the_reference_resolves_to() -> None:
    tools = _Recorder()
    found = operator_declarations(IMAGE, FakeImageInspector(digest="sha256:abc"), tools)
    assert found.inputs("endoflife") == {"product": "go"}
    assert found.inputs("scorecarddev") == {}
    assert found.gaps == ()
    assert tools.seen == [
        (
            ImageReference(registry="ghcr.io", repository="o/r", tag="sha256:abc"),
            PREDICATE_TYPE,
        )
    ]


def test_a_digest_reference_is_used_as_is() -> None:
    tools = _Recorder()
    image = ImageReference(registry="ghcr.io", repository="o/r", tag="sha256:def")
    operator_declarations(image, FakeImageInspector(digest=None), tools)
    assert tools.seen[0][0] == image


def test_lookup_failures_are_gaps() -> None:
    class _Failing(FakeImageInspector):
        def get_digest(self, reference):
            raise RegistryError("401")

    failed = operator_declarations(IMAGE, _Failing(), FakeToolRunner())
    assert failed.gaps == ("subject digest lookup failed: 401",)
    missing = operator_declarations(
        IMAGE, FakeImageInspector(digest=None), FakeToolRunner()
    )
    assert missing.gaps == ("registry returned no digest for the reference",)
    assert missing.inputs("endoflife") == {}


def test_a_predicate_without_analyzers_declares_nothing() -> None:
    tools = FakeToolRunner(verified_attestations=[_statement({"analyzers": "x"})])
    found = operator_declarations(IMAGE, FakeImageInspector(), tools)
    assert found.analyzers == {}


def test_latest_predicate_parses_attested_at() -> None:
    # Text order would pick "...T9" over "...T13": the datetime must be compared.
    late = {"analyzers": {}, "attested_at": "2026-12-18T13:05:25.123456+00:00"}
    early = {"analyzers": {"a": {}}, "attested_at": "2026-12-18T09:00:00+00:00"}
    undated = {"analyzers": {"b": {}}}
    garbled = {"analyzers": {"c": {}}, "attested_at": "yesterday"}
    naive = {"analyzers": {"d": {}}, "attested_at": "2026-12-18T10:00:00"}
    statements = [_statement(p) for p in (late, early, undated, garbled, naive)]
    statements.append({"predicate": "not a mapping"})
    assert latest_predicate(statements) is late
    assert latest_predicate([]) == {}
    # On a tie the last listed wins.
    assert latest_predicate([_statement(undated), _statement(garbled)]) is garbled


def test_signer_gaps_are_reported_next_to_what_verified() -> None:
    tools = FakeToolRunner(
        verified_attestations=[
            _statement({"analyzers": {"endoflife": {"product": "go"}}})
        ],
        attestation_gaps=["signer sha256:aa: 503"],
    )
    found = operator_declarations(IMAGE, FakeImageInspector(), tools)
    assert found.inputs("endoflife") == {"product": "go"}
    assert found.gaps == (
        "declarations attestation verification failed: signer sha256:aa: 503",
    )
