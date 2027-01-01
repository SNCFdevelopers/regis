"""The conclusion of a playbook: accepted, refused, inconclusive, or none."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest
import yaml
from click.testing import CliRunner

from regis.adapters.driving.cli.cli import main
from regis.core.application.playbook_runner import validate_report
from regis.core.domain.errors import PlaybookError
from regis.core.domain.playbook.evaluator import evaluate
from regis.core.domain.playbook.verdict import headline
from tests.test_tier_icon import _minimal_report, _schema_validator

MISSING = "results.size.layer_count > 0"
NOT_A_BOOLEAN = "1 + 1"
OK = {"name": "OK", "accepts": True, "condition": "true"}
KO = {"name": "KO", "condition": "true"}


def _stored_report() -> dict[str, Any]:
    report = _minimal_report()
    report["request"] |= {
        "url": "r/x:t",
        "analyzers": [],
        "timestamp": "2027-01-01T00:00:00Z",
    }
    return report


def _rule(condition: str, level: str = "critical") -> dict[str, Any]:
    return {"slug": "r", "level": level, "condition": condition}


def _conclusion(tiers: list[dict], *rules: dict) -> str | None:
    playbook = {"name": "p", "tiers": tiers, "rules": list(rules)}
    return evaluate(playbook, _minimal_report()).get("conclusion")


def test_an_accepting_tier_accepts():
    assert _conclusion([OK, KO], _rule("true")) == "accepted"


def test_another_tier_refuses():
    assert _conclusion([KO, OK], _rule("true")) == "refused"


def test_no_tier_reached_refuses():
    assert _conclusion([{**OK, "condition": "false"}], _rule("true")) == "refused"


@pytest.mark.parametrize("tiers", [[], [KO], [{**KO, "accepts": False}]])
def test_no_accepting_tier_gives_no_conclusion(tiers):
    assert _conclusion(tiers, _rule(MISSING)) is None


@pytest.mark.parametrize("tiers", [[OK], [KO, OK]])
def test_an_incomplete_critical_rule_is_inconclusive(tiers):
    assert _conclusion(tiers, _rule(MISSING)) == "inconclusive"


@pytest.mark.parametrize("unfinished", [MISSING, NOT_A_BOOLEAN])
def test_a_certain_critical_failure_refuses_whatever_is_unfinished(unfinished):
    rules = [{**_rule("false"), "slug": "failed"}, _rule(unfinished)]
    assert _conclusion([KO, OK], *rules) == "refused"
    # the tier that could not be computed cannot hide the failure either
    assert _conclusion([{**OK, "condition": MISSING}, KO], *rules) == "refused"


def test_a_critical_failure_alone_does_not_refuse():
    failed = {**_rule("false"), "slug": "failed"}
    assert _conclusion([OK], failed) == "accepted"
    # on an accepting tier, or on none, what is unfinished leaves a doubt
    assert _conclusion([OK], failed, _rule(MISSING)) == "inconclusive"
    nothing = [{**OK, "condition": "false"}]
    assert _conclusion(nothing, failed, _rule(MISSING)) == "inconclusive"


def test_a_failure_below_critical_does_not_settle_a_doubt():
    failed = {**_rule("false", "warning"), "slug": "failed"}
    assert _conclusion([KO, OK], failed, _rule(MISSING)) == "inconclusive"


def test_an_incomplete_rule_below_critical_still_concludes():
    assert _conclusion([OK], _rule(MISSING, "warning")) == "accepted"


def test_a_disabled_critical_rule_does_not_count():
    assert _conclusion([OK], {**_rule(MISSING), "enable": False}) == "accepted"


@pytest.mark.parametrize("level", ["critical", "warning", "info"])
def test_a_rule_in_error_is_inconclusive(level):
    assert _conclusion([OK], _rule(NOT_A_BOOLEAN, level)) == "inconclusive"


@pytest.mark.parametrize("condition", [MISSING, NOT_A_BOOLEAN])
def test_a_tier_that_could_not_be_computed_is_inconclusive(condition, caplog):
    assert _conclusion([{**KO, "condition": condition}, OK]) == "inconclusive"
    assert "could not compute the condition of tier 'KO'" in caplog.text


def test_a_tier_after_the_one_reached_does_not_count():
    assert _conclusion([OK, {**KO, "condition": MISSING}]) == "accepted"


def _envelope(tiers: list[dict]) -> dict:
    return {
        "apiVersion": "regis.io/v1alpha1",
        "kind": "Playbook",
        "metadata": {"name": "t", "labels": {"app.kubernetes.io/version": "1.0.0"}},
        "spec": {"tiers": tiers},
    }


def test_playbook_schema_validates_accepts():
    _schema_validator().validate(_envelope([OK, KO]))
    with pytest.raises(jsonschema.ValidationError):
        _schema_validator().validate(_envelope([{**OK, "accepts": "yes"}]))


def test_result_schema_refuses_another_conclusion():
    report = _stored_report()
    result = evaluate({"name": "p", "tiers": [OK], "rules": []}, report)
    validate_report({**report, "playbooks": [result]})
    with pytest.raises(PlaybookError):
        validate_report({**report, "playbooks": [{**result, "conclusion": "maybe"}]})


def test_headline_shows_the_conclusion():
    assert headline("Gold", "🥇", 95, "accepted") == "🥇 Gold · 95/100 · accepted"
    assert headline(None, None, 0, None) == "⚪ Unrated · 0/100"


def test_evaluate_concludes_with_the_playbook_it_replays(tmp_path: Path):
    stored = tmp_path / "stored.json"
    playbooks = {}
    for name, tiers in {"lax": [OK], "strict": [KO, OK], "silent": [KO]}.items():
        playbooks[name] = tmp_path / f"{name}.yaml"
        playbooks[name].write_text(yaml.safe_dump(_envelope(tiers)), encoding="utf-8")
    # The stored report holds the conclusion of another playbook.
    earlier = {"playbook_name": "earlier", "score": 0, "conclusion": "accepted"}
    stored.write_text(json.dumps({**_stored_report(), "playbooks": [earlier]}))

    args = [a for path in playbooks.values() for a in ("-p", str(path))]
    run = CliRunner().invoke(
        main, ["evaluate", str(stored), *args, "-D", str(tmp_path), "-o", "new.json"]
    )

    assert run.exit_code == 0, run.output
    judged = json.loads((tmp_path / "new.json").read_text(encoding="utf-8"))
    conclusions = [pb.get("conclusion") for pb in judged["playbooks"]]
    assert conclusions == ["accepted", "refused", None]
