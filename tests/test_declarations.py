"""Operator declarations read from a verified attestation (ADR local/0023)."""

from __future__ import annotations

import json
from importlib import resources

import jsonschema

from regis.core.domain.declarations import (
    PREDICATE_TYPE,
    SCHEMA_FILE,
    latest_predicate,
    operator_declarations,
)
from regis.core.domain.errors import RegistryError
from regis.core.model.image_reference import ImageReference
from tests.fakes import FakeImageInspector, FakeToolRunner

IMAGE = ImageReference(registry="ghcr.io", repository="o/r", tag="1.0")
AT = "2026-12-18T10:00:00Z"


def _statement(predicate: object) -> dict:
    return {"predicateType": PREDICATE_TYPE, "predicate": predicate}


class _Recorder(FakeToolRunner):
    def __init__(self) -> None:
        super().__init__()
        self.seen: list[tuple[ImageReference, str]] = []

    def verified_attestations(self, image, predicate_type):
        self.seen.append((image, predicate_type))
        return [
            _statement(
                {"analyzers": {"endoflife": {"product": "go"}}, "attested_at": AT}
            )
        ], []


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


def test_the_published_schema_is_a_valid_json_schema() -> None:
    text = resources.files("regis.schemas").joinpath(SCHEMA_FILE).read_text()
    jsonschema.Draft202012Validator.check_schema(json.loads(text))


def test_a_predicate_off_the_schema_is_ignored_and_reported() -> None:
    tools = FakeToolRunner(
        verified_attestations=[_statement({"analyzers": "x", "attested_at": AT})]
    )
    found = operator_declarations(IMAGE, FakeImageInspector(), tools)
    assert found.analyzers == {}
    assert found.gaps == (
        "declarations predicate ignored: analyzers: 'x' is not of type 'object'",
    )


def test_latest_predicate_parses_attested_at() -> None:
    # Text order would pick "...T9" over "...T13": the datetime must be compared.
    late = {"analyzers": {}, "attested_at": "2026-12-18T13:05:25.123456+00:00"}
    early = {"analyzers": {"a": {}}, "attested_at": "2026-12-18T09:00:00+00:00"}
    statements = [_statement(p) for p in (late, early)]
    assert latest_predicate(statements) == (late, ())
    assert latest_predicate([]) == ({}, ())
    # On a tie the last listed wins.
    tie = {"analyzers": {"b": {}}, "attested_at": "2026-12-18T13:05:25.123456Z"}
    assert latest_predicate([_statement(late), _statement(tie)])[0] is tie


def test_latest_predicate_ignores_what_it_cannot_order() -> None:
    good = {"analyzers": {"a": {}}, "attested_at": AT}
    undated = {"analyzers": {"b": {}}}
    garbled = {"analyzers": {"c": {}}, "attested_at": "yesterday"}
    naive = {"analyzers": {"d": {}}, "attested_at": "2026-12-18T10:00:00"}
    statements = [_statement(p) for p in (good, undated, garbled, naive)]
    statements.append({"predicate": "not a mapping"})
    predicate, gaps = latest_predicate(statements)
    assert predicate is good
    assert gaps == (
        "declarations predicate ignored: 'attested_at' is a required property",
        "declarations predicate ignored: Invalid isoformat string: 'yesterday'",
        "declarations predicate ignored: attested_at '2026-12-18T10:00:00' has no UTC offset",
        "declarations predicate ignored: 'not a mapping' is not of type 'object'",
    )


def test_signer_gaps_are_reported_next_to_what_verified() -> None:
    tools = FakeToolRunner(
        verified_attestations=[
            _statement(
                {"analyzers": {"endoflife": {"product": "go"}}, "attested_at": AT}
            )
        ],
        attestation_gaps=["signer sha256:aa: 503"],
    )
    found = operator_declarations(IMAGE, FakeImageInspector(), tools)
    assert found.inputs("endoflife") == {"product": "go"}
    assert found.gaps == (
        "declarations attestation verification failed: signer sha256:aa: 503",
    )
