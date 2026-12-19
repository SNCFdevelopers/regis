"""Vulnerability filters are CEL predicates on `results.cve.vulnerabilities` (#906)."""

from __future__ import annotations

from typing import Any

import pytest

from regis.core.domain.rules.check import playbook_errors
from regis.core.domain.rules.evaluator import evaluate_rules


def _vuln(vid: str, **fields: Any) -> dict[str, Any]:
    entry = {
        "VulnerabilityID": vid,
        "PkgName": "p",
        "PkgType": "deb",
        "InstalledVersion": "1",
        "Severity": "CRITICAL",
        "Fixed": False,
        "FixState": "not-fixed",
        "KnownExploited": False,
    }
    entry.update(fields)
    return entry


def _vulnerabilities() -> list[dict[str, Any]]:
    return [
        _vuln("CVE-a", FixState="wont-fix", EPSS=0.004),
        _vuln("CVE-b", KnownExploited=True, EPSS=0.9, KEVDateAdded="2026-01-02"),
        _vuln("CVE-c", Severity="LOW", Fixed=True, FixState="fixed"),
        _vuln("GHSA-d", PkgType="go-module", Fixed=True, FixState="fixed"),
    ]


def _judge(
    criterion: str, options: dict[str, Any], vulnerabilities: Any = None
) -> dict[str, Any]:
    cve = {"vulnerabilities": _vulnerabilities()}
    if vulnerabilities is not None:
        cve["vulnerabilities"] = vulnerabilities
    report = {
        "request": {"registry": "docker.io", "analyzers": ["cve"]},
        "results": {"cve": cve},
    }
    rule = {"provider": "cve", "criterion": criterion, "slug": "r", "options": options}
    res = evaluate_rules(report, {"rules": [rule]})
    return next(r for r in res["rules"] if r["slug"] == "r")


@pytest.mark.parametrize(
    ("where", "count"),
    [
        ('v.FixState == "not-fixed"', 1),
        ('v.FixState in ["wont-fix", "not-fixed"]', 2),
        ("v.KnownExploited", 1),
        ("!v.KnownExploited", 3),
        ("has(v.EPSS) && v.EPSS >= 0.1", 1),
        ('v.PkgType in ["deb", "apk"] && v.Fixed', 1),
        ('!(v.PkgType in ["deb", "apk"])', 1),
        ('v.Severity == "CRITICAL" && !v.VulnerabilityID.startsWith("CVE-")', 1),
        ("true", 4),
    ],
)
def test_where_counts(where: str, count: int) -> None:
    assert _judge("cve-matching", {"where": where, "max_count": count})["passed"]
    failed = _judge("cve-matching", {"where": where, "max_count": count - 1})
    assert failed["status"] == ("failed" if count else "passed")


def test_fail_message_names_the_filter() -> None:
    entry = _judge("cve-matching", {"where": "v.KnownExploited"})
    assert entry["status"] == "failed"
    assert "v.KnownExploited" in entry["message"]


def test_a_missing_field_makes_the_rule_incomplete() -> None:
    entry = _judge("cve-matching", {"where": "v.EPSS >= 0.1"})
    assert entry["status"] == "incomplete"
    assert entry["missing_keys"] == ["results.cve.vulnerabilities.2.EPSS"]


def test_explanation_keeps_the_list_not_every_item() -> None:
    many = [_vuln(f"CVE-{i}") for i in range(50)]
    entry = _judge("cve-matching", {"where": "v.KnownExploited"}, many)
    assert entry["observed"] == {"results.cve.vulnerabilities": "<list of 50>"}


def test_missing_scan_is_incomplete() -> None:
    report = {"request": {"registry": "docker.io", "analyzers": []}, "results": {}}
    rule = {
        "provider": "cve",
        "criterion": "cve-matching",
        "slug": "r",
        "options": {"where": "v.KnownExploited"},
    }
    entry = evaluate_rules(report, {"rules": [rule]})["rules"][0]
    assert entry["status"] == "incomplete"
    assert entry["passed"] is False


@pytest.mark.parametrize(
    "options",
    [
        {},
        {"where": ""},
        {"where": "v.KnownExploited)"},
        {"where": "true).size() > 0 || (true"},
    ],
)
def test_a_bad_where_is_a_condition_error(options: dict[str, Any]) -> None:
    entry = _judge("cve-matching", options)
    assert entry["status"] == "error"
    assert entry["passed"] is False


def test_known_exploited_criterion() -> None:
    assert _judge("cve-known-exploited", {})["status"] == "failed"
    assert _judge("cve-known-exploited", {"max_count": 1})["status"] == "passed"


def _spec(where: Any) -> dict[str, Any]:
    rule = {"provider": "cve", "criterion": "cve-matching", "options": {"where": where}}
    return {"rules": [rule]}


def test_load_time_check_reads_the_item_schema() -> None:
    assert playbook_errors(_spec('v.FixState == "wont-fix"')) == []
    errors = playbook_errors(_spec('v.FixStat == "wont-fix"'))
    assert len(errors) == 1
    assert errors[0].startswith("rules[0]: ")
    assert "has no field 'FixStat'" in errors[0]


def test_load_time_check_refuses_a_bad_where() -> None:
    assert playbook_errors(_spec("v.KnownExploited)"))
    assert playbook_errors(_spec(None))


def test_load_time_check_skips_other_rules() -> None:
    spec = {
        "rules": [
            {"provider": "cve", "criterion": "cve-count"},
            {"provider": "nope", "criterion": "x"},
            {"slug": "custom"},
        ]
    }
    assert playbook_errors(spec) == []


def test_reference_page_shows_the_expression_param() -> None:
    from regis.adapters.driving.cli.commands.rules import _render_rule_markdown
    from regis.core.domain.analyzers.cve import CveAnalyzer

    template = next(
        t for t in CveAnalyzer.default_criteria() if t["slug"] == "cve-matching"
    )
    page = _render_rule_markdown({**template, "provider": "cve"})
    assert "| `where` | required | A CEL expression |" in page
    assert "where: <CEL expression>" in page
