"""JudgeReport: one report and its playbooks in, one emitted verdict out."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from regis.core.application.judge_report import Breach, JudgedReport, JudgeReport
from regis.core.application.playbook_runner import load_playbooks
from regis.core.domain.errors import PlaybookError
from regis.core.model.report import REPORT_SCHEMA_VERSION
from tests.fakes import FakePresentationRenderer, FakeReportSink


def _playbook(
    tmp_path, name: str, accepts: bool, level: str = "critical", extra=""
) -> str:
    """Write a playbook of one rule, ``<name>-rule``, that passes when *accepts*."""
    path = tmp_path / f"{name}.yaml"
    path.write_text(
        "apiVersion: regis.io/v1alpha1\nkind: Playbook\n"
        f"metadata:\n  name: {name}\n  labels:\n"
        "    app.kubernetes.io/version: 1.0.0\n"
        "spec:\n  rules:\n    - provider: core\n"
        "      criterion: registry-domain-whitelist\n"
        f"      slug: {name}-rule\n      level: {level}\n"
        f"      options:\n        domains: [{'r.test' if accepts else 'x.test'}]\n"
        + extra,
        encoding="utf-8",
    )
    return str(path)


_DECORATED = (
    "  tiers:\n    - name: Gold\n      condition: rules_summary.score == 100\n"
    "  badges:\n    - slug: b\n      scope: B\n      class: success\n"
    "      value: v\n      condition: rules_summary.score == 100\n"
    "  links:\n    - label: L\n      url: https://x.example/\n"
)


def _report(**extra: Any) -> dict[str, Any]:
    return {
        "schemaVersion": 7,
        "version": "0.0.0",
        "request": {
            "url": "a:1",
            "registry": "r.test",
            "repository": "a",
            "tag": "1",
            "digest": "sha256:d",
            "analyzers": ["size"],
            "timestamp": "2026-12-19T12:00:00+00:00",
        },
        "results": {"size": {"analyzer": "size", "layer_count": 5}},
        **extra,
    }


def _judge(report: dict, *paths: str, **kwargs: Any) -> JudgedReport:
    use_case = JudgeReport(
        sink=FakeReportSink(), presentation=FakePresentationRenderer()
    )
    return use_case.run(report, load_playbooks(paths), formats=["json"], **kwargs)


def test_emits_what_it_returns(tmp_path) -> None:
    sink, presentation = FakeReportSink(), FakePresentationRenderer()
    judged = JudgeReport(sink=sink, presentation=presentation).run(
        _report(),
        load_playbooks((_playbook(tmp_path, "p", True),)),
        formats=["json", "md"],
    )
    ((emitted, formats),) = sink.emitted
    assert emitted.payload == judged.report
    assert formats == ("json", "md")
    assert presentation.rendered[0].payload == judged.report


def test_a_report_off_the_schema_is_not_emitted(tmp_path) -> None:
    sink, presentation = FakeReportSink(), FakePresentationRenderer()
    report = _report()
    del report["request"]
    with pytest.raises(PlaybookError, match="request"):
        JudgeReport(sink=sink, presentation=presentation).run(
            report,
            load_playbooks((_playbook(tmp_path, "p", True),)),
            formats=["json"],
        )
    assert sink.emitted == [] and presentation.rendered == []


def test_the_report_given_is_left_as_it_is(tmp_path) -> None:
    report = _report()
    before = copy.deepcopy(report)
    _judge(report, _playbook(tmp_path, "a", True), _playbook(tmp_path, "b", False))
    assert report == before


def test_an_earlier_verdict_leaves_no_trace(tmp_path) -> None:
    plain = _playbook(tmp_path, "plain", True)
    decorated = _playbook(tmp_path, "decorated", True, extra=_DECORATED)
    first = _judge(_report(), decorated).report
    (verdict,) = first["playbooks"]
    assert (verdict["tier"], len(verdict["badges"])) == ("Gold", 1)
    assert len(first["links"]) == 1
    assert _judge(first, plain).report == _judge(_report(), plain).report


@pytest.mark.parametrize("order", [("lax", "strict"), ("strict", "lax")])
def test_every_playbook_counts_whatever_the_order(tmp_path, order) -> None:
    paths = {
        "lax": _playbook(tmp_path, "lax", True),
        "strict": _playbook(tmp_path, "strict", False),
    }
    judged = _judge(_report(), *(paths[name] for name in order))
    assert judged.breaches("critical") == [Breach("strict", "strict-rule")]


def test_a_playbook_does_not_see_the_rules_of_another(tmp_path) -> None:
    a, b = _playbook(tmp_path, "a", False), _playbook(tmp_path, "b", True)
    both = _judge(_report(), a, b).report["playbooks"]
    assert both == [
        _judge(_report(), a).report["playbooks"][0],
        _judge(_report(), b).report["playbooks"][0],
    ]


def test_breaches_respect_the_level(tmp_path) -> None:
    judged = _judge(_report(), _playbook(tmp_path, "p", False, level="warning"))
    assert judged.breaches("critical") == []
    assert judged.breaches("warning") == [Breach("p", "p-rule")]
    assert judged.breaches("none") == []


def test_the_builtin_playbook_judges_when_none_is_given() -> None:
    judged = _judge(_report())
    assert len(judged.report["playbooks"]) == 1
    assert judged.report["playbooks"][0]["rules"]


def test_a_version_7_report_is_judged_into_the_current_format(tmp_path) -> None:
    """Its copies of the first playbook go, so that one place alone holds a verdict."""
    path = _playbook(tmp_path, "p", False)
    fresh = _judge(_report(), path).report
    first = fresh["playbooks"][0]
    old = {
        **fresh,
        **{"schemaVersion": 7, "playbook": first, "tier": "Gold", "tier_id": "gold"},
        **{"rules": first["rules"], "rules_summary": first["rules_summary"]},
        "badges": [],
    }
    assert _judge(old, path).report == fresh
    assert fresh["schemaVersion"] == REPORT_SCHEMA_VERSION


def test_a_later_version_is_not_lowered(tmp_path) -> None:
    later = {**_report(), "schemaVersion": REPORT_SCHEMA_VERSION + 1}
    judged = _judge(later, _playbook(tmp_path, "p", True)).report
    assert judged["schemaVersion"] == REPORT_SCHEMA_VERSION + 1
