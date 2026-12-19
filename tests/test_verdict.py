from regis.core.domain.playbook.verdict import (
    Verdict,
    VerdictBadge,
    badge_emoji,
    build_verdict,
    format_counts,
    tier_label,
)


def _verdict(**kw):
    base = dict(
        evaluated=True,
        tier=None,
        tier_icon=None,
        score=0,
        total=0,
        passed=0,
        failed=0,
        incomplete=0,
        worst_level=None,
    )
    base.update(kw)
    return Verdict(**base)


def test_format_counts_is_english_with_severity_square():
    v = _verdict(total=20, passed=17, failed=2, incomplete=1, worst_level="critical")
    assert (
        format_counts(v) == "17/20 rules · 2 failed · 1 incomplete · worst: 🟥 critical"
    )


def test_format_counts_all_pass():
    v = _verdict(total=3, passed=3)
    assert format_counts(v) == "3/3 rules · all pass ✓"


def _report(**pb):
    return {"playbooks": [pb]}


def test_build_verdict_from_playbooks_zero():
    report = _report(
        tier="Silver",
        tier_icon="🥈",
        rules_summary={"score": 78, "total": 20, "passed": 17},
        rules=[
            {
                "slug": "cve-critical",
                "level": "critical",
                "passed": False,
                "status": "failed",
                "message": "1 critical CVE (max 0)",
            },
            {
                "slug": "cve-high",
                "level": "warning",
                "passed": False,
                "status": "failed",
                "message": "12 high CVEs (max 10)",
            },
            {
                "slug": "scorecard-min",
                "level": "warning",
                "passed": False,
                "status": "incomplete",
                "message": "data unavailable",
            },
            *[
                {
                    "slug": f"ok-{i}",
                    "level": "info",
                    "passed": True,
                    "status": "passed",
                    "message": "",
                }
                for i in range(17)
            ],
        ],
        badge_labels=[
            {"name": "CVE: Critical", "class": "error"},
            {"name": "CVE: High", "class": "warning"},
        ],
    )
    v = build_verdict(report)
    assert v.evaluated is True
    assert v.tier == "Silver"
    assert v.tier_icon == "🥈"
    assert v.score == 78
    assert (v.total, v.passed, v.failed, v.incomplete) == (20, 17, 2, 1)
    assert v.worst_level == "critical"
    assert v.badges == [
        VerdictBadge(label="CVE: Critical", klass="error"),
        VerdictBadge(label="CVE: High", klass="warning"),
    ]
    assert [f.slug for f in v.failures] == ["cve-critical", "cve-high"]
    assert [i.slug for i in v.incompletes] == ["scorecard-min"]


def test_build_verdict_no_playbook_not_evaluated():
    v = build_verdict({"results": {}})
    assert v.evaluated is False
    assert v.tier is None and v.score == 0


def test_build_verdict_no_tier_matched():
    v = build_verdict(
        _report(
            rules_summary={"score": 42, "total": 1, "passed": 0},
            rules=[],
            badge_labels=[],
        )
    )
    assert v.tier is None
    assert v.tier_icon is None


def test_tier_label_variants():
    assert tier_label(None, None) == "⚪ Unrated"
    assert tier_label("Gold", "🥇") == "🥇 Gold"
    assert tier_label("Production-Ready", None) == "🏷️ Production-Ready"


def test_badge_emoji_mapping():
    assert badge_emoji("error") == "🟥"
    assert badge_emoji("warning") == "🟧"
    assert badge_emoji("success") == "🟩"
    assert badge_emoji("information") == ""


def test_worst_level_warning_when_no_critical():
    # Locks the severity ordering: with no critical failure, worst is warning.
    v = build_verdict(
        _report(
            rules_summary={"score": 80, "total": 2, "passed": 1},
            rules=[
                {
                    "slug": "info-rule",
                    "level": "info",
                    "passed": False,
                    "status": "failed",
                    "message": "minor",
                },
                {
                    "slug": "warn-rule",
                    "level": "warning",
                    "passed": False,
                    "status": "failed",
                    "message": "watch out",
                },
            ],
            badge_labels=[],
        )
    )
    assert v.worst_level == "warning"


def test_build_verdict_from_top_level_hoisted_fields():
    # No `playbooks` key: build_verdict falls back to top-level hoisted fields
    # (the `--evaluate`/rerun shape).
    report = {
        "tier": "Gold",
        "rules_summary": {"score": 100, "total": 1, "passed": 1},
        "rules": [
            {
                "slug": "ok",
                "level": "info",
                "passed": True,
                "status": "passed",
                "message": "",
            },
        ],
        "badge_labels": [],
    }
    v = build_verdict(report)
    assert v.evaluated is True
    assert v.tier == "Gold"
    assert v.tier_icon is None
    assert (v.passed, v.failed, v.incomplete) == (1, 0, 0)


def test_errored_rules_are_counted_apart():
    report = _report(
        rules_summary={"score": 0, "total": 3, "passed": 0},
        rules=[
            {"slug": "a", "level": "critical", "passed": False, "status": "failed"},
            {"slug": "b", "level": "info", "passed": False, "status": "incomplete"},
            {"slug": "c", "level": "info", "passed": False, "status": "error"},
        ],
    )
    v = build_verdict(report)
    assert v.failed == 1 and v.incomplete == 1
    assert [e.slug for e in v.errors] == ["c"]
    assert format_counts(v).startswith("0/3 rules · 1 failed · 1 incomplete · 1 error")


def test_format_counts_errors_only():
    v = _verdict(total=2, passed=0)
    v = Verdict(**{**v.__dict__, "errors": [v_line("x"), v_line("y")]})
    assert format_counts(v) == "0/2 rules · 2 errors"


def v_line(slug):
    from regis.core.domain.playbook.verdict import RuleLine

    return RuleLine(slug=slug, level="info", message="Condition error: x")
