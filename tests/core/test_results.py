"""Changing one result of a stored report."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from regis.core.domain.results import (
    inputs_differ,
    with_metadata,
    with_result,
    without_result,
)

REPORT: dict[str, Any] = {
    "results": {"a": {"n": 1}, "b": {"n": 1}},
    "producers": {"a": {"depends_on": "image"}, "b": {"depends_on": "time"}},
    "metadata": {"team": "x"},
}


@pytest.fixture(autouse=True)
def _unchanged():
    before = copy.deepcopy(REPORT)
    yield
    assert REPORT == before


def test_with_result_replaces_the_result_and_its_producer() -> None:
    changed = with_result(REPORT, "a", {"n": 2}, {"depends_on": "call"})
    assert changed["results"] == {"a": {"n": 2}, "b": {"n": 1}}
    assert changed["producers"]["a"] == {"depends_on": "call"}
    assert changed["producers"]["b"] == REPORT["producers"]["b"]


def test_a_report_without_producers_gets_no_partial_object() -> None:
    changed = with_result({}, "a", {"n": 2}, {"depends_on": "call"})
    assert changed == {"results": {"a": {"n": 2}}}


def test_without_result_drops_both() -> None:
    changed = without_result(REPORT, "a")
    assert set(changed["results"]) == set(changed["producers"]) == {"b"}
    assert without_result({}, "a") == {}


def test_with_metadata_replaces_or_removes() -> None:
    assert with_metadata(REPORT, {"team": "y"})["metadata"] == {"team": "y"}
    assert "metadata" not in with_metadata(REPORT, {})


def _differ(report: dict, **given: Any) -> str | None:
    call: dict[str, Any] = {"metadata": {}, "has_vex": False, "has_sources": False}
    return inputs_differ(report, **{**call, **given})


def _cve(source: str) -> dict[str, Any]:
    return {"results": {"cve": {"vex": {"documents": [{"source": source}]}}}}


def test_results_answer_a_call_with_the_same_inputs() -> None:
    assert _differ(REPORT) is None
    assert _differ(REPORT, metadata={"team": "other"}) is None
    declared = {"analyzers": {"endoflife": {"product": "nodejs"}}}
    assert _differ({"metadata": declared}, metadata=declared) is None
    assert _differ(_cve("attestation")) is None


def test_results_do_not_answer_a_call_with_other_inputs() -> None:
    declared = {"analyzers": {"endoflife": {"product": "nodejs"}}}
    assert "analyzers.*" in (_differ(REPORT, metadata=declared) or "")
    assert "analyzers.*" in (_differ({"metadata": declared}) or "")
    assert "--source" in (_differ(REPORT, has_sources=True) or "")
    assert "--vex" in (_differ(REPORT, has_vex=True) or "")
    assert "--vex" in (_differ(_cve("file")) or "")
