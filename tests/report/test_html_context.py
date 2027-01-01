"""Unit tests for the pure view-model builder _build_context."""

from regis.adapters.driven.report.html import _build_context


def _report(results=None, rules=None, tier="Gold", score=92):
    rules = rules if rules is not None else []
    return {
        "schemaVersion": 5,
        "request": {"registry": "r", "repository": "library/nginx", "tag": "1.27"},
        "results": results if results is not None else {},
        "playbooks": [
            {
                "playbook_name": "p",
                "tier": tier,
                "rules": rules,
                "rules_summary": {
                    "score": score,
                    "total": [r["slug"] for r in rules],
                    "passed": [r["slug"] for r in rules if r["passed"]],
                },
            }
        ],
    }


_FAILING_CVE_RULE = {
    "slug": "no-critical-cve",
    "level": "critical",
    "passed": False,
    "status": "failed",
    "message": "1 critical CVE",
    "analyzers": ["cve"],
}


class TestToc:
    def test_one_entry_per_analyzer(self):
        ctx = _build_context(
            _report(results={"cve": {"analyzer": "cve"}, "oci": {"analyzer": "oci"}}),
            "all",
        )
        slugs = [e["slug"] for e in ctx["toc"]]
        assert slugs == ["cve", "oci"]

    def test_status_reflects_failing_analyzers(self):
        ctx = _build_context(
            _report(
                results={"cve": {"analyzer": "cve"}, "oci": {"analyzer": "oci"}},
                rules=[_FAILING_CVE_RULE],
            ),
            "all",
        )
        status = {e["slug"]: e["status"] for e in ctx["toc"]}
        assert status == {"cve": "fail", "oci": "pass"}

    def test_respects_slug_filter(self):
        ctx = _build_context(
            _report(results={"cve": {}, "oci": {}}),
            "cve",
        )
        assert [e["slug"] for e in ctx["toc"]] == ["cve"]


class TestFailingAnalyzers:
    def test_collects_analyzers_of_failed_rules(self):
        ctx = _build_context(
            _report(
                results={"cve": {}, "oci": {}},
                rules=[
                    _FAILING_CVE_RULE,
                    {
                        "slug": "ok-rule",
                        "level": "info",
                        "passed": True,
                        "status": "passed",
                        "message": "",
                        "analyzers": ["oci"],
                    },
                ],
            ),
            "all",
        )
        assert ctx["failing_analyzers"] == {"cve"}

    def test_empty_when_all_pass(self):
        ctx = _build_context(_report(results={"cve": {}}), "all")
        assert ctx["failing_analyzers"] == set()

    def test_excludes_incomplete_rules(self):
        ctx = _build_context(
            _report(
                results={"cve": {}},
                rules=[
                    {
                        "slug": "maybe-cve",
                        "level": "critical",
                        "passed": False,
                        "status": "incomplete",
                        "message": "",
                        "analyzers": ["cve"],
                    }
                ],
            ),
            "all",
        )
        assert ctx["failing_analyzers"] == set()

    def test_sourced_from_playbooks_when_present(self):
        report = {
            "schemaVersion": 5,
            "request": {"registry": "r", "repository": "x", "tag": "t"},
            "results": {"cve": {}},
            "playbooks": [
                {
                    "tier": "Gold",
                    "rules_summary": {"score": 50, "total": ["a"], "passed": []},
                    "rules": [
                        {
                            "slug": "a",
                            "level": "critical",
                            "passed": False,
                            "status": "failed",
                            "message": "boom",
                            "analyzers": ["cve"],
                        }
                    ],
                }
            ],
        }
        ctx = _build_context(report, "all")
        assert ctx["failing_analyzers"] == {"cve"}
        assert {e["slug"]: e["status"] for e in ctx["toc"]} == {"cve": "fail"}


class TestSeverity:
    def test_present_when_cve_analyzer(self):
        ctx = _build_context(
            _report(
                results={
                    "cve": {
                        "critical_count": 0,
                        "high_count": 1,
                        "medium_count": 4,
                        "low_count": 12,
                    }
                }
            ),
            "all",
        )
        sev = {c["css"]: c["count"] for c in ctx["severity"]}
        assert sev == {"critical": 0, "high": 1, "medium": 4, "low": 12}
        assert [c["label"] for c in ctx["severity"]] == [
            "critical",
            "high",
            "medium",
            "low",
        ]

    def test_absent_without_cve_analyzer(self):
        ctx = _build_context(_report(results={"oci": {}}), "all")
        assert ctx["severity"] is None

    def test_missing_counts_default_to_zero(self):
        ctx = _build_context(_report(results={"cve": {}}), "all")
        assert all(c["count"] == 0 for c in ctx["severity"])


class TestTriage:
    def test_lists_failures_and_flags_not_clear(self):
        ctx = _build_context(
            _report(results={"cve": {}}, rules=[_FAILING_CVE_RULE], score=80),
            "all",
        )
        triage = ctx["triage"]
        assert triage["clear"] is False
        assert [f["slug"] for f in triage["failures"]] == ["no-critical-cve"]

    def test_clear_when_all_pass(self):
        ctx = _build_context(
            _report(
                results={"cve": {}},
                rules=[
                    {
                        "slug": "ok",
                        "level": "info",
                        "passed": True,
                        "status": "passed",
                        "message": "",
                        "analyzers": ["cve"],
                    }
                ],
                score=100,
            ),
            "all",
        )
        assert ctx["triage"]["clear"] is True
        assert ctx["triage"]["failures"] == []

    def test_none_when_not_evaluated(self):
        ctx = _build_context(
            {
                "request": {"registry": "r", "repository": "x", "tag": "t"},
                "results": {},
            },
            "all",
        )
        assert ctx["triage"] is None

    def test_not_clear_when_only_incomplete(self):
        ctx = _build_context(
            _report(
                results={"cve": {}},
                rules=[
                    {
                        "slug": "cve-scan",
                        "level": "warning",
                        "passed": False,
                        "status": "incomplete",
                        "message": "scanner unavailable",
                        "analyzers": ["cve"],
                    }
                ],
                score=90,
            ),
            "all",
        )
        triage = ctx["triage"]
        assert triage["failures"] == []
        assert [i["slug"] for i in triage["incompletes"]] == ["cve-scan"]
        assert triage["clear"] is False

    def test_not_clear_when_a_condition_errs(self):
        ctx = _build_context(
            _report(
                results={"cve": {}},
                rules=[
                    {
                        "slug": "bad-condition",
                        "level": "info",
                        "passed": False,
                        "status": "error",
                        "message": "Condition error: x",
                    }
                ],
                score=90,
            ),
            "all",
        )
        triage = ctx["triage"]
        assert [e["slug"] for e in triage["errors"]] == ["bad-condition"]
        assert triage["clear"] is False


class TestRefusalFields:
    def test_failure_carries_fact_threshold_and_description(self):
        rule = {
            **_FAILING_CVE_RULE,
            "description": "No critical CVE",
            "observed": {"results.cve.critical_count": 1},
            "threshold": {"max_count": 0},
            "missing_keys": [],
        }
        failure = _build_context(_report(results={"cve": {}}, rules=[rule]), "all")[
            "verdict"
        ]["failures"][0]
        assert failure["description"] == "No critical CVE"
        assert failure["observed"] == {"results.cve.critical_count": 1}
        assert failure["threshold"] == {"max_count": 0}
        assert failure["analyzers"] == ["cve"]

    def test_incomplete_carries_missing_keys(self):
        rule = {
            "slug": "age",
            "level": "warning",
            "passed": False,
            "status": "incomplete",
            "message": "stale",
            "missing_keys": ["results.freshness"],
        }
        incomplete = _build_context(_report(rules=[rule]), "all")["verdict"][
            "incompletes"
        ][0]
        assert incomplete["missing_keys"] == ["results.freshness"]

    def test_playbook_identity_from_playbook_result(self):
        report = {
            "request": {"registry": "r", "repository": "x", "tag": "t"},
            "results": {},
            "playbooks": [
                {
                    "playbook_name": "pilot-sncf",
                    "playbook_version": "1.2.0",
                    "ruleset_hash": "sha256:abc",
                    "tier": "quarantine",
                    "rules": [_FAILING_CVE_RULE],
                    "rules_summary": {"score": 0, "total": 1},
                }
            ],
        }
        playbook = _build_context(report, "all")["verdict"]["playbook"]
        assert playbook == {
            "name": "pilot-sncf",
            "version": "1.2.0",
            "ruleset_hash": "sha256:abc",
        }
