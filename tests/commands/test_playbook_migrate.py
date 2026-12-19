"""Tests de `regis playbook migrate` (vocabulaire `rule` → `criterion`).

Le codemod réécrit deux surfaces d'un playbook utilisateur :

1. la clé de référence de template ``rule:`` → ``criterion:`` ;
2. les références ``rule.`` (conditions CEL) et ``${rule.…}`` (messages)
   → ``criterion.`` / ``${criterion.…}``.

Les conditions CEL ne connaissent que ``criterion`` : avant migration, une
condition qui lit ``rule.`` est incomplète.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from regis.adapters.driving.cli.commands.playbook import (
    _migrate_condition,
    _migrate_message,
    _migrate_playbook_data,
    playbook_group,
)
from regis.core.domain.rules.evaluator import evaluate_rules

# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #

# A playbook that exercises BOTH surfaces:
#   - a template-reference entry using the legacy `rule:` key,
#   - a fully custom rule whose condition references `rule.params.*`
#     and whose messages interpolate `${rule.…}`, including a NESTED
#     interpolation `${results.cve.${rule.params.level}_count}`.
_LEGACY_PLAYBOOK = """\
# yaml-language-server: $schema=../../schemas/playbook/v1alpha1/playbook.schema.json
apiVersion: regis.io/v1alpha1
kind: Playbook
metadata:
  name: legacy
  title: Legacy Playbook
  labels:
    app.kubernetes.io/version: 1.0.0
spec:
  rules:
    # Template reference using the legacy key.
    - provider: cve
      rule: cve-count          # <- legacy template-reference key
      slug: cve-critical
      level: critical
      options:
        level: critical
        max_count: 0
    # A fully custom rule referencing rule.params in condition + messages,
    # and the BARE `rule` name (the whole criterion object).
    - slug: custom-cve-gate
      provider: custom
      level: warning
      params:
        level: critical
        threshold: 0
      condition: has(rule.params) && results.cve.critical_count > rule.params.threshold
      messages:
        pass: "OK: ${results.cve.${rule.params.level}_count} <= ${rule.params.threshold}"
        fail: "FAIL: ${results.cve.${rule.params.level}_count} > ${rule.params.threshold}"
"""

_SAMPLE_REPORT = {
    "request": {"registry": "docker.io", "analyzers": ["cve"]},
    "results": {
        "cve": {
            "critical_count": 3,
            "high_count": 5,
            "fixed_count": 0,
        }
    },
}


def _write(tmp_path: Path, text: str) -> Path:
    pb = tmp_path / "playbook.yaml"
    pb.write_text(text, encoding="utf-8")
    return pb


# --------------------------------------------------------------------------- #
# Unit tests — the fragile bits
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("rule.params.x > 0", "criterion.params.x > 0"),
        ("has(rule)", "has(criterion)"),
        ("criterion.params.x > 0", "criterion.params.x > 0"),
        ("rules_summary.score > 90", "rules_summary.score > 90"),
        ('rules["age"].passed', 'rules["age"].passed'),
        ("results.x.rule == 1", "results.x.rule == 1"),
        ("ruler > 1", "ruler > 1"),
    ],
)
def test_migrate_condition(source: str, expected: str) -> None:
    assert _migrate_condition(source) == expected
    assert _migrate_condition(expected) == expected  # idempotent


def test_migrate_condition_leaves_non_strings() -> None:
    assert _migrate_condition(None) is None


def test_migrate_message_simple() -> None:
    assert (
        _migrate_message("threshold is ${rule.params.threshold}")
        == "threshold is ${criterion.params.threshold}"
    )


def test_migrate_message_nested_interpolation() -> None:
    # Inner ${rule.…} rewritten; outer ${results.…} preserved intact.
    src = "${results.cve.${rule.params.level}_count} > ${rule.params.threshold}"
    expected = (
        "${results.cve.${criterion.params.level}_count} > ${criterion.params.threshold}"
    )
    assert _migrate_message(src) == expected


def test_migrate_message_leaves_results_alone() -> None:
    assert _migrate_message("${results.cve.critical_count}") == (
        "${results.cve.critical_count}"
    )


def test_migrate_message_idempotent() -> None:
    src = "${results.cve.${criterion.params.level}_count}"
    assert _migrate_message(src) == src


def test_migrate_playbook_data_renames_key_and_refs() -> None:
    data = yaml.safe_load(_LEGACY_PLAYBOOK)
    _migrate_playbook_data(data)
    rules = data["spec"]["rules"]
    # 1. template-reference key renamed.
    assert "rule" not in rules[0]
    assert rules[0]["criterion"] == "cve-count"
    # other keys untouched.
    assert rules[0]["provider"] == "cve"
    assert rules[0]["slug"] == "cve-critical"
    # 2. condition + messages rewritten.
    custom = rules[1]
    assert custom["condition"] == (
        "has(criterion.params) && results.cve.critical_count > criterion.params.threshold"
    )
    assert "${criterion.params.level}" in custom["messages"]["pass"]
    assert (
        "${results.cve.${criterion.params.level}_count}" in custom["messages"]["fail"]
    )


# --------------------------------------------------------------------------- #
# Safety-net invariant: migration MUST NOT change evaluation
# --------------------------------------------------------------------------- #


def _status(result: dict, slug: str) -> str:
    return next(r["status"] for r in result["rules"] if r["slug"] == slug)


def test_migration_makes_legacy_conditions_evaluate(tmp_path: Path) -> None:
    """CEL conditions know `criterion` only: a legacy `rule.` condition reads a
    missing name, so the rule is incomplete until the playbook is migrated."""
    pb = _write(tmp_path, _LEGACY_PLAYBOOK)

    before = yaml.safe_load(pb.read_text(encoding="utf-8"))
    res_before = evaluate_rules(_SAMPLE_REPORT, {"rules": before["spec"]["rules"]})
    assert _status(res_before, "custom-cve-gate") == "incomplete"

    CliRunner().invoke(playbook_group, ["migrate", "-i", str(pb)])

    after = yaml.safe_load(pb.read_text(encoding="utf-8"))
    res_after = evaluate_rules(_SAMPLE_REPORT, {"rules": after["spec"]["rules"]})
    assert _status(res_after, "custom-cve-gate") == "passed"
    assert _status(res_after, "cve-critical") == _status(res_before, "cve-critical")


def test_migration_silences_deprecation_warning(tmp_path: Path) -> None:
    """The legacy ``rule:`` key warns on every evaluation until it is migrated."""
    pb = _write(tmp_path, _LEGACY_PLAYBOOK)
    before = yaml.safe_load(pb.read_text(encoding="utf-8"))

    with pytest.warns(DeprecationWarning):
        evaluate_rules(_SAMPLE_REPORT, {"rules": before["spec"]["rules"]})

    CliRunner().invoke(playbook_group, ["migrate", "-i", str(pb)])

    after = yaml.safe_load(pb.read_text(encoding="utf-8"))
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        evaluate_rules(_SAMPLE_REPORT, {"rules": after["spec"]["rules"]})


def test_migrate_idempotent(tmp_path: Path) -> None:
    """migrate(migrate(pb)) == migrate(pb)."""
    pb = _write(tmp_path, _LEGACY_PLAYBOOK)
    CliRunner().invoke(playbook_group, ["migrate", "-i", str(pb)])
    once = pb.read_text(encoding="utf-8")
    CliRunner().invoke(playbook_group, ["migrate", "-i", str(pb)])
    twice = pb.read_text(encoding="utf-8")
    assert twice == once
    # And no legacy tokens remain.
    assert "rule:" not in twice
    assert "${rule." not in twice


# --------------------------------------------------------------------------- #
# CLI shape
# --------------------------------------------------------------------------- #


def test_migrate_stdout_default_does_not_touch_file(tmp_path: Path) -> None:
    pb = _write(tmp_path, _LEGACY_PLAYBOOK)
    original = pb.read_text(encoding="utf-8")
    result = CliRunner().invoke(playbook_group, ["migrate", str(pb)])
    assert result.exit_code == 0, result.output
    # Migrated content goes to stdout.
    assert "criterion: cve-count" in result.output
    assert "${criterion.params.level}" in result.output
    # File on disk is unchanged in default (stdout) mode.
    assert pb.read_text(encoding="utf-8") == original


def test_migrate_in_place_rewrites_file(tmp_path: Path) -> None:
    pb = _write(tmp_path, _LEGACY_PLAYBOOK)
    result = CliRunner().invoke(playbook_group, ["migrate", "--in-place", str(pb)])
    assert result.exit_code == 0, result.output
    text = pb.read_text(encoding="utf-8")
    assert "criterion: cve-count" in text
    assert "rule: cve-count" not in text
    assert "${criterion.params.level}" in text


def test_migrate_preserves_comments(tmp_path: Path) -> None:
    pb = _write(tmp_path, _LEGACY_PLAYBOOK)
    CliRunner().invoke(playbook_group, ["migrate", "-i", str(pb)])
    text = pb.read_text(encoding="utf-8")
    # ruamel round-trip keeps the leading schema comment.
    assert "yaml-language-server" in text


def test_migrate_already_migrated_is_noop(tmp_path: Path) -> None:
    pb = _write(tmp_path, _LEGACY_PLAYBOOK)
    CliRunner().invoke(playbook_group, ["migrate", "-i", str(pb)])
    once = pb.read_text(encoding="utf-8")
    result = CliRunner().invoke(playbook_group, ["migrate", "-i", str(pb)])
    assert result.exit_code == 0, result.output
    assert pb.read_text(encoding="utf-8") == once


# A hand-written playbook that is already `criterion`-native: the legacy `rule`
# vocabulary is entirely absent (template-reference key, condition var paths and
# message interpolations all use `criterion`). Migration must round-trip it
# byte-for-byte.
_CRITERION_NATIVE_PLAYBOOK = """\
# yaml-language-server: $schema=../../schemas/playbook/v1alpha1/playbook.schema.json
apiVersion: regis.io/v1alpha1
kind: Playbook
metadata:
  name: native
  title: Criterion-native Playbook
  labels:
    app.kubernetes.io/version: 1.0.0
spec:
  rules:
    - provider: cve
      criterion: cve-count
      slug: cve-critical
      level: critical
      options:
        level: critical
        max_count: 0
    - slug: custom-cve-gate
      provider: custom
      level: warning
      params:
        level: critical
        threshold: 0
      condition: has(criterion.params) && results.cve.critical_count > criterion.params.threshold
      messages:
        pass: "OK: ${results.cve.${criterion.params.level}_count} <= ${criterion.params.threshold}"
        fail: "FAIL: ${results.cve.${criterion.params.level}_count} > ${criterion.params.threshold}"
"""


def test_migrate_malformed_yaml_raises_friendly_error(tmp_path: Path) -> None:
    """A malformed playbook surfaces a friendly ClickException, not a traceback."""
    # Unbalanced flow mapping — ruamel raises during load.
    pb = _write(tmp_path, "spec:\n  rules: [ {rule: cve-count\n")
    result = CliRunner().invoke(playbook_group, ["migrate", "-i", str(pb)])
    # Friendly ClickException -> exit code 1 with the message on stderr/stdout,
    # NOT an unhandled exception bubbling a raw ruamel traceback to the user.
    assert result.exit_code != 0
    assert "Failed to load playbook" in result.output
    assert not isinstance(result.exception, SystemExit) or result.exit_code == 1
    assert "Traceback (most recent call last)" not in result.output


def test_migrate_criterion_native_roundtrips_byte_identical(tmp_path: Path) -> None:
    """An already-`criterion`-only playbook round-trips byte-for-byte."""
    pb = _write(tmp_path, _CRITERION_NATIVE_PLAYBOOK)
    original = pb.read_text(encoding="utf-8")
    result = CliRunner().invoke(playbook_group, ["migrate", "-i", str(pb)])
    assert result.exit_code == 0, result.output
    assert pb.read_text(encoding="utf-8") == original


def test_migrate_integrations_gitlab_to_presentation():
    data = {
        "apiVersion": "regis.io/v1alpha1",
        "kind": "Playbook",
        "metadata": {"name": "p"},
        "spec": {
            "rules": [],
            "integrations": {
                "gitlab": {
                    "badges": ["score"],
                    "checklist": [{"label": "legacy item"}],
                    "templates": [{"url": "gh:org/t"}],
                }
            },
        },
    }
    _migrate_playbook_data(data)

    assert "integrations" not in data["spec"]
    pres = data["spec"]["presentation"]
    assert pres["badges"] == ["score"]
    # the deprecated singular `checklist` is folded into `checklists`
    assert pres["checklists"] == [{"items": [{"label": "legacy item"}]}]
    assert pres["templates"] == [{"url": "gh:org/t"}]


def test_migrate_presentation_is_idempotent():
    data = {
        "apiVersion": "regis.io/v1alpha1",
        "kind": "Playbook",
        "metadata": {"name": "p"},
        "spec": {"rules": [], "presentation": {"badges": ["score"]}},
    }
    _migrate_playbook_data(data)
    assert data["spec"]["presentation"] == {"badges": ["score"]}
    assert "integrations" not in data["spec"]


def test_migrate_leaves_non_gitlab_integration_untouched():
    from regis.adapters.driving.cli.commands.playbook import _migrate_playbook_data

    data = {
        "apiVersion": "regis.io/v1alpha1",
        "kind": "Playbook",
        "metadata": {"name": "p"},
        "spec": {"rules": [], "integrations": {"github": {"foo": "bar"}}},
    }
    _migrate_playbook_data(data)
    # no gitlab sub-key: integrations is left as-is, no presentation created
    assert data["spec"]["integrations"] == {"github": {"foo": "bar"}}
    assert "presentation" not in data["spec"]
