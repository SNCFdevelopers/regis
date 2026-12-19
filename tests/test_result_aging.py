"""Inputs digest and aged results in ``producers`` (issue #977)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from regis.adapters.driving.cli.cli import main
from regis.core.application.analyze_image import AnalyzeImage
from regis.core.application.evaluate import Evaluate
from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.analyzers.endoflife import EndOfLifeAnalyzer
from regis.core.domain.producers import (
    AgedResult,
    aged_results,
    format_duration,
    inputs_digest,
    parse_duration,
)
from tests.fakes import (
    FakeImageInspector,
    FakePresentationRenderer,
    FakeReportSink,
    FakeToolRunner,
)

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
DAY = timedelta(days=1)


def _use_case() -> AnalyzeImage:
    return AnalyzeImage(
        tools=FakeToolRunner(),
        inspector_factory=lambda image: FakeImageInspector(),
        sink=FakeReportSink(),
        presentation=FakePresentationRenderer(),
    )


class _Reads(BaseAnalyzer):
    name = "reads"
    meta_schema_file = "meta/analyzers/reads.schema.json"

    def analyze(self, ctx: Any) -> dict:  # pragma: no cover - never run
        return {}


class _ReadsNothing(_Reads):
    name = "plain"
    meta_schema_file = ""


# --- inputs digest ------------------------------------------------------------


def test_digest_is_canonical() -> None:
    assert inputs_digest({"b": 1, "a": "é"}) == inputs_digest({"a": "é", "b": 1})
    assert inputs_digest({"a": 1}) != inputs_digest({"a": 2})
    assert inputs_digest({}).startswith("sha256:")
    assert len(inputs_digest({})) == len("sha256:") + 64


def test_analyzer_with_inputs_records_the_digest_of_its_meta() -> None:
    meta = {"analyzers": {"reads": {"product": "nodejs"}, "other": {"x": 1}}}
    entry = _use_case().producer_of(_Reads, {}, meta)
    assert entry["inputs_digest"] == inputs_digest({"product": "nodejs"})


def test_analyzer_with_inputs_and_no_meta_digests_an_empty_mapping() -> None:
    assert _use_case().producer_of(_Reads, {})["inputs_digest"] == inputs_digest({})
    entry = _use_case().producer_of(_Reads, {}, {"analyzers": "garbage"})
    assert entry["inputs_digest"] == inputs_digest({})


def test_analyzer_without_inputs_records_no_digest() -> None:
    meta = {"analyzers": {"plain": {"x": 1}}}
    assert "inputs_digest" not in _use_case().producer_of(_ReadsNothing, {}, meta)


@pytest.mark.parametrize("returned", ["not a mapping", RuntimeError("plugin bug")])
def test_a_bad_inputs_reader_records_no_digest(returned: Any) -> None:
    def _reader(report: dict, declared: Any) -> Any:
        if isinstance(returned, Exception):
            raise returned
        return returned

    cls = type("_Bad", (_Reads,), {"name": "bad", "inputs_of": staticmethod(_reader)})
    assert "inputs_digest" not in _use_case().producer_of(cls, {})


def test_endoflife_digests_what_it_resolved_whatever_the_source() -> None:
    from_label = {
        "product": "nodejs",
        "product_source": "label",
        "version": "22",
        "version_source": "label",
        "is_eol": False,
    }
    from_meta = {**from_label, "product_source": "meta", "version_source": "meta"}
    label = _use_case().producer_of(EndOfLifeAnalyzer, from_label)["inputs_digest"]
    meta = _use_case().producer_of(EndOfLifeAnalyzer, from_meta)["inputs_digest"]
    assert label != meta
    assert label == inputs_digest(
        {
            k: from_label[k]
            for k in ("product", "product_source", "version", "version_source")
        }
    )


def test_failed_endoflife_falls_back_on_its_meta() -> None:
    stub = {"analyzer": "endoflife", "error": {"type": "tool", "message": "x"}}
    meta = {"analyzers": {"endoflife": {"product": "nodejs"}}}
    entry = _use_case().producer_of(EndOfLifeAnalyzer, stub, meta)
    assert entry["inputs_digest"] == inputs_digest({"product": "nodejs"})


def test_full_run_passes_the_meta_to_the_entry() -> None:
    class _Run(_Reads):
        def analyze(self, ctx: Any) -> dict:
            return {"analyzer": "reads"}

        def validate(self, report: dict) -> None:
            pass

    meta = {"analyzers": {"reads": {"v": "1"}}}
    from regis.core.model.image_reference import ImageReference

    with patch(
        "regis.core.application.analyze_image.run_playbooks",
        lambda paths, report, **kwargs: dict(report),
    ):
        report = (
            _use_case()
            .run_and_evaluate(
                ImageReference(registry="r.test", repository="a", tag="1"),
                {"reads": _Run},
                url="a:1",
                digest="sha256:d",
                formats=["json"],
                metadata=meta,
            )
            .report
        )
    assert report["producers"]["reads"]["inputs_digest"] == inputs_digest({"v": "1"})


# --- durations ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("90m", timedelta(minutes=90)),
        ("24h", DAY),
        (" 7d ", 7 * DAY),
        ("30s", timedelta(seconds=30)),
        ("0h", timedelta(0)),
    ],
)
def test_parse_duration(text: str, expected: timedelta) -> None:
    assert parse_duration(text) == expected


@pytest.mark.parametrize("text", ["", "24", "h", "1.5h", "2w", "-1d", "1d2h"])
def test_parse_duration_refuses(text: str) -> None:
    with pytest.raises(ValueError, match="invalid duration"):
        parse_duration(text)


@pytest.mark.parametrize(
    ("delta", "expected"),
    [
        (timedelta(days=3, hours=2, minutes=5), "3d 2h"),
        (timedelta(hours=5, minutes=12), "5h 12m"),
        (timedelta(seconds=40), "40s"),
        (timedelta(0), "0s"),
        (timedelta(seconds=-5), "0s"),
    ],
)
def test_format_duration(delta: timedelta, expected: str) -> None:
    assert format_duration(delta) == expected


# --- aged results ----------------------------------------------------------------


def _report(
    timestamp: Any = "2026-12-15T12:00:00+00:00", **producers: dict
) -> dict[str, Any]:
    return {
        "request": {"timestamp": timestamp},
        "results": {name: {"analyzer": name} for name in producers},
        "producers": producers,
    }


def test_image_and_call_results_never_age() -> None:
    report = _report(sbom={"depends_on": "image"}, metadata={"depends_on": "call"})
    assert aged_results(report, now=NOW, max_age=timedelta(0)) == []


def test_time_result_ages_from_the_analysis_date() -> None:
    report = _report(freshness={"depends_on": "time"})
    assert aged_results(report, now=NOW, max_age=DAY) == [
        AgedResult("freshness", "time", 4 * DAY)
    ]
    assert aged_results(report, now=NOW, max_age=5 * DAY) == []


def test_database_result_ages_from_the_database_build_date() -> None:
    entry = {"depends_on": "database", "database": {"built_at": "2026-12-01T12:00:00Z"}}
    report = _report(timestamp="2026-12-19T11:00:00+00:00", cve=entry)
    assert aged_results(report, now=NOW, max_age=DAY) == [
        AgedResult("cve", "database", 18 * DAY)
    ]


def test_database_result_without_build_date_ages_from_the_analysis_date() -> None:
    report = _report(cve={"depends_on": "database", "database": {"built_at": "nope"}})
    assert aged_results(report, now=NOW, max_age=DAY)[0].age == 4 * DAY


def test_unreadable_date_is_reported_as_aged() -> None:
    report = _report(timestamp="not a date", freshness={"depends_on": "time"})
    assert aged_results(report, now=NOW, max_age=DAY) == [
        AgedResult("freshness", "time", None)
    ]
    report["request"] = "garbage"
    assert aged_results(report, now=NOW, max_age=DAY)[0].age is None


def test_naive_timestamp_reads_as_utc() -> None:
    report = _report(timestamp="2026-12-19T10:00:00", freshness={"depends_on": "time"})
    assert aged_results(report, now=NOW, max_age=timedelta(hours=1))[
        0
    ].age == timedelta(hours=2)


def test_failed_and_missing_results_are_skipped() -> None:
    report = _report(
        freshness={"depends_on": "time"}, popularity={"depends_on": "time"}
    )
    report["results"]["freshness"] = {"analyzer": "freshness", "error": {}}
    del report["results"]["popularity"]
    report["producers"]["odd"] = "garbage"
    assert aged_results(report, now=NOW, max_age=DAY) == []


def test_report_without_producers_gives_nothing() -> None:
    assert aged_results({"results": {}}, now=NOW, max_age=DAY) == []


@pytest.mark.parametrize(
    ("aged", "expected"),
    [
        (
            AgedResult("cve", "database", 3 * DAY),
            "results.cve was matched against a database built 3d ago (over 1d).",
        ),
        (
            AgedResult("freshness", "time", 2 * DAY),
            "results.freshness depends on the date and was produced 2d ago (over 1d).",
        ),
        (
            AgedResult("cve", "database", None),
            "results.cve may have aged: its vulnerability database has no readable build date.",
        ),
        (
            AgedResult("freshness", "time", None),
            "results.freshness may have aged: the report has no readable analysis date.",
        ),
    ],
)
def test_describe(aged: AgedResult, expected: str) -> None:
    assert aged.describe(DAY) == expected


# --- regis evaluate -------------------------------------------------------------


def _evaluate(report: dict, **kwargs: Any) -> list[str]:
    warnings: list[str] = []
    Evaluate(sink=FakeReportSink(), presentation=FakePresentationRenderer()).run(
        report,
        formats=["json"],
        replay=False,
        on_warning=warnings.append,
        now=NOW,
        **kwargs,
    )
    return warnings


def test_evaluate_warns_about_each_aged_result() -> None:
    report = _report(freshness={"depends_on": "time"}, sbom={"depends_on": "image"})
    assert _evaluate(report, max_age=DAY) == [
        "results.freshness depends on the date and was produced 4d ago (over 1d)."
    ]


def test_evaluate_warns_when_the_report_has_no_producers() -> None:
    warnings = _evaluate({"results": {}}, max_age=DAY)
    assert len(warnings) == 1 and "no producers" in warnings[0]


def test_evaluate_checks_nothing_without_max_age() -> None:
    assert _evaluate(_report(freshness={"depends_on": "time"})) == []


def test_evaluate_uses_the_clock_by_default() -> None:
    warnings: list[str] = []
    Evaluate(sink=FakeReportSink(), presentation=FakePresentationRenderer()).run(
        _report(freshness={"depends_on": "time"}),
        formats=["json"],
        replay=False,
        max_age=DAY,
        on_warning=warnings.append,
    )
    assert len(warnings) == 1


def _cli(tmp_path: Any, *args: str) -> Any:
    report = {
        "version": "0.0.0",
        "schemaVersion": 7,
        "request": {
            "url": "a:1",
            "registry": "r.test",
            "repository": "a",
            "tag": "1",
            "digest": "sha256:d",
            "analyzers": ["freshness"],
            "timestamp": "2020-01-01T00:00:00+00:00",
        },
        "results": {"freshness": {"analyzer": "freshness"}},
        "producers": {"freshness": {"depends_on": "time"}},
    }
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report))
    sink = FakeReportSink()
    with (
        patch(
            "regis.adapters.driving.cli.commands.analyze.build_evaluate",
            return_value=Evaluate(sink=sink, presentation=FakePresentationRenderer()),
        ),
        patch(
            "regis.core.application.evaluate.run_playbooks",
            lambda paths, report, **kwargs: dict(report),
        ),
        patch("regis.core.application.evaluate.validate_report"),
    ):
        return CliRunner().invoke(main, ["evaluate", str(path), *args])


def test_cli_warns_and_still_replays(tmp_path: Any) -> None:
    result = _cli(tmp_path)
    assert result.exit_code == 0, result.output
    assert "Warning: results.freshness depends on the date" in result.output
    assert "(over 1d)" in result.output


def test_cli_max_age_raises_the_limit(tmp_path: Any) -> None:
    result = _cli(tmp_path, "--max-age", "36500d")
    assert result.exit_code == 0, result.output
    assert "results.freshness" not in result.output


def test_cli_refuses_a_bad_max_age(tmp_path: Any) -> None:
    result = _cli(tmp_path, "--max-age", "soon")
    assert result.exit_code == 2
    assert "invalid duration" in result.output


def test_schema_accepts_a_digest_and_refuses_a_malformed_one() -> None:
    import jsonschema

    from tests.test_result_producers import _MINIMAL, _report_schema_validator

    validator = _report_schema_validator()
    entry = {"depends_on": "time", "inputs_digest": inputs_digest({})}
    validator.validate({**_MINIMAL, "producers": {"sbom": entry}})
    with pytest.raises(jsonschema.ValidationError):
        validator.validate(
            {**_MINIMAL, "producers": {"sbom": {**entry, "inputs_digest": "md5:x"}}}
        )
