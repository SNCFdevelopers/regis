"""The oci user-blacklist criterion refuses every spelling of root."""

import pytest

from regis.core.domain.rules.evaluator import evaluate_rules


def _status(user, options=None):
    report = {
        "request": {"registry": "docker.io", "analyzers": ["oci"]},
        "results": {"oci": {"platforms": [{"user": user}]}},
    }
    rule = {"provider": "oci", "criterion": "user-blacklist", "slug": "no-root"}
    if options:
        rule["options"] = options
    res = evaluate_rules(report, {"rules": [rule]})
    entry = next(r for r in res["rules"] if r["slug"] == "no-root")
    return entry["status"], entry["message"]


@pytest.mark.parametrize("user", ["", "root", "0", "0:0", "0:1000", "root:root"])
def test_root_fails(user):
    status, message = _status(user)
    assert status == "failed"
    assert "root" in message


@pytest.mark.parametrize("user", ["101:101", "999", "app", "rootless", "1000:0"])
def test_non_root_passes(user):
    assert _status(user)[0] == "passed"


@pytest.mark.parametrize("user", ["1000:1000", "", "0"])
def test_custom_forbidden_user_and_root_fail(user):
    assert _status(user, {"forbidden_user": "1000:1000"})[0] == "failed"


def test_unreadable_user_is_incomplete():
    assert _status(None)[0] == "incomplete"


def test_empty_user_message_says_no_user():
    assert "no user" in _status("")[1]


def test_no_platform_is_incomplete():
    report = {
        "request": {"registry": "docker.io", "analyzers": ["oci"]},
        "results": {"oci": {"platforms": []}},
    }
    rule = {"provider": "oci", "criterion": "user-blacklist", "slug": "no-root"}
    res = evaluate_rules(report, {"rules": [rule]})
    entry = res["rules"][0]
    assert entry["status"] == "incomplete"
    assert entry["missing_keys"] == ["results.oci.platforms.0"]
