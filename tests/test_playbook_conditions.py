"""Playbook-level conditions (tiers, badges, links, presentation)."""

from regis.core.domain.playbook.conditions import ConditionResult, evaluate_condition


def test_absent_condition_returns_none():
    assert evaluate_condition(None, {}) is None
    assert evaluate_condition("", {}) is None


def test_condition_holds_with_complete_data():
    res = evaluate_condition("x == 1", {"x": 1})
    assert isinstance(res, ConditionResult)
    assert res.passed is True and res.incomplete is False and res.holds


def test_missing_data_is_incomplete():
    res = evaluate_condition("results.cve.critical_count == 0", {"results": {}})
    assert res is not None
    assert res.incomplete is True and not res.holds


def test_runtime_error_is_an_error():
    res = evaluate_condition("1 / 0 == 0", {})
    assert res is not None
    assert res.error and not res.passed and not res.holds


def test_syntax_error_is_an_error():
    res = evaluate_condition("x ==", {"x": 1})
    assert res is not None
    assert res.error and not res.holds


def test_rules_are_read_by_slug():
    rules = [{"slug": "cve-critical", "passed": False}, {"slug": "age", "passed": True}]
    assert evaluate_condition('!rules["cve-critical"].passed', {"rules": rules}).holds
    assert evaluate_condition("rules.age.passed", {"rules": rules}).holds
    assert not evaluate_condition('"no-root" in rules', {"rules": rules}).holds
