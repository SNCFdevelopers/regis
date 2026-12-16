"""The cve-count-by-package criterion counts by package type and fix state."""

import pytest

from regis.core.domain.rules.evaluator import cve_count, evaluate_rules


def _vuln(severity="CRITICAL", fixed=True):
    v = {
        "VulnerabilityID": "CVE-1",
        "PkgName": "p",
        "InstalledVersion": "1",
        "Severity": severity,
    }
    if fixed is not None:
        v["Fixed"] = fixed
    return v


def _targets(fixed_key=True):
    k = (lambda f: f) if fixed_key else (lambda f: None)
    return [
        {
            "Target": "deb",
            "Vulnerabilities": [
                _vuln(fixed=k(True)),
                _vuln(fixed=k(True)),
                _vuln(fixed=k(False)),
                _vuln("HIGH", k(True)),
            ],
        },
        {"Target": "go-module", "Vulnerabilities": [_vuln(fixed=k(True))]},
    ]


def _rule(options, targets=None):
    report = {
        "request": {"registry": "docker.io", "analyzers": ["cve"]},
        "results": {"cve": {"targets": _targets() if targets is None else targets}},
    }
    rule = {
        "provider": "cve",
        "criterion": "cve-count-by-package",
        "slug": "scoped",
        "options": options,
    }
    res = evaluate_rules(report, {"rules": [rule]})
    return next(r for r in res["rules"] if r["slug"] == "scoped")


OS = ["deb", "apk"]
FIXABLE = {"package_types": OS, "fix": "available"}
UNFIXED = {"package_types": OS, "fix": "unavailable"}
EMBEDDED = {"package_types": OS, "exclude_package_types": True}


@pytest.mark.parametrize(
    ("scope", "expected"), [(FIXABLE, 2), (UNFIXED, 1), (EMBEDDED, 1)]
)
def test_counts(scope, expected):
    assert cve_count(_targets(), {"level": "critical", **scope}) == expected
    assert _rule(scope)["status"] == "failed"
    assert _rule({**scope, "max_count": expected})["status"] == "passed"


def test_three_rules_partition_every_critical():
    total = sum(
        cve_count(_targets(), {"level": "critical", **s})
        for s in (FIXABLE, UNFIXED, EMBEDDED)
    )
    assert total == 4  # every CRITICAL entry above, counted once


def test_unknown_type_counted_only_when_excluding():
    targets = [{"Target": "unknown", "Vulnerabilities": [_vuln()]}]
    assert cve_count(targets, {"level": "critical", **EMBEDDED}) == 1
    assert cve_count(targets, {"level": "critical", **FIXABLE}) == 0


def test_level_is_case_insensitive():
    assert cve_count(_targets(), {"level": "High", "package_types": OS}) == 1


def test_malformed_input_counts_nothing():
    assert cve_count([], None) == 0
    assert cve_count(["x", {"Target": "deb", "Vulnerabilities": None}], {}) == 0


def test_fail_message_names_the_scope():
    message = _rule(FIXABLE)["message"]
    assert "critical" in message
    assert "deb" in message and "apk" in message
    assert "available" in message


def test_missing_fixed_is_incomplete_with_fix_restriction():
    entry = _rule(FIXABLE, _targets(fixed_key=False))
    assert entry["status"] == "incomplete"
    assert entry["missing_keys"][0].endswith("Vulnerabilities.0.Fixed")


def test_missing_fixed_is_counted_without_fix_restriction():
    entry = _rule({"package_types": OS}, _targets(fixed_key=False))
    assert entry["status"] == "failed"


def test_cve_count_template_unchanged():
    from regis.core.domain.analyzers.cve import CveAnalyzer

    tmpl = next(c for c in CveAnalyzer.default_criteria() if c["slug"] == "cve-count")
    assert tmpl["params"] == {"level": "critical", "max_count": 0}
    assert "cve_count" not in str(tmpl["condition"])


def test_missing_scan_fails_closed():
    """No ``results.cve`` (scanner timeout, analyzer skipped) must not pass (#903)."""
    assert cve_count(None, {}) is None
    report = {
        "request": {"registry": "docker.io", "analyzers": ["metadata"]},
        "results": {},
    }
    rule = {
        "provider": "cve",
        "criterion": "cve-count-by-package",
        "slug": "scoped",
        "options": {"level": "critical", "max_count": 0, "package_types": OS},
    }
    res = evaluate_rules(report, {"rules": [rule]})
    entry = next(r for r in res["rules"] if r["slug"] == "scoped")
    assert entry["passed"] is False
    assert entry["status"] == "incomplete"


def _signals():
    base = {"PkgName": "p", "InstalledVersion": "1", "Severity": "CRITICAL"}
    return [
        {
            "Target": "deb",
            "Vulnerabilities": [
                {
                    **base,
                    "VulnerabilityID": "a",
                    "FixState": "wont-fix",
                    "KnownExploited": False,
                    "EPSS": 0.004,
                },
                {
                    **base,
                    "VulnerabilityID": "b",
                    "FixState": "not-fixed",
                    "KnownExploited": True,
                    "EPSS": 0.9,
                },
                {
                    **base,
                    "VulnerabilityID": "c",
                    "FixState": "fixed",
                    "KnownExploited": False,
                    "Severity": "LOW",
                },
            ],
        }
    ]


@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        ({"level": "critical", "fix_states": ["not-fixed"]}, 1),
        ({"level": "critical", "fix_states": ["wont-fix", "not-fixed"]}, 2),
        ({"level": "any", "known_exploited": "no"}, 2),
        ({"level": "any", "known_exploited": "yes"}, 1),
        ({"level": "critical", "min_epss": 0.1}, 1),
        ({"level": "any", "min_epss": 0.001}, 2),  # no EPSS counts as 0
    ],
)
def test_signal_filters(scope, expected):
    assert cve_count(_signals(), {"exclude_package_types": True, **scope}) == expected


def test_missing_kev_field_is_incomplete():
    entry = _rule({"level": "critical", "known_exploited": "yes", "package_types": OS})
    assert entry["status"] == "incomplete"
    assert entry["missing_keys"][0].endswith("Vulnerabilities.0.KnownExploited")


def test_known_exploited_criterion():
    report = {
        "request": {"registry": "docker.io", "analyzers": ["cve"]},
        "results": {"cve": {"targets": _signals()}},
    }
    rule = {"provider": "cve", "criterion": "cve-known-exploited", "slug": "kev"}
    res = evaluate_rules(report, {"rules": [rule]})
    entry = next(r for r in res["rules"] if r["slug"] == "kev")
    assert entry["status"] == "failed"
