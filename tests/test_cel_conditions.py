"""CEL conditions: evaluation, read tracking and the checks made at load time."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import jsonschema
import pytest

import regis.core.domain.rules.evaluator  # noqa: F401  (registers cve_count, days_until)
from regis.core.domain.playbook.loader import load_playbook
from regis.core.domain.rules import cel
from regis.core.domain.rules.check import (
    condition_errors,
    field_error,
    iter_conditions,
    playbook_errors,
)
from regis.core.domain.rules.evaluator import get_criterion_templates


def _status(source: str, context: dict) -> str:
    return cel.evaluate(source, context).status


# --------------------------------------------------------------------- evaluation


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("results.cve.critical_count == 0", "passed"),
        ("results.cve.critical_count > 0", "failed"),
        ("results.sbom.has_sbom", "incomplete"),
        # CEL absorbs the error of a missing field in `||`; regis does not.
        ("results.sbom.has_sbom || true", "incomplete"),
        ('!(results.sbom.licenses.exists(l, l in ["GPL-3.0"]))', "incomplete"),
        # has() tests presence without reading.
        ("has(results.sbom)", "failed"),
        ("!has(results.sbom) || results.sbom.has_sbom", "passed"),
        ("has(results.cve) && results.cve.critical_count == 0", "passed"),
        ("has(results.sbom) ? results.sbom.has_sbom : true", "passed"),
        # A null value is missing data.
        ("results.cve.fixed_count == 0", "incomplete"),
        # A name the context lacks is missing data too.
        ("nowhere.x == 1", "incomplete"),
        # Errors: types, calls, non-bool results.
        ('results.cve.critical_count > "a"', "error"),
        ("1 / 0 == 0", "error"),
        ("results.cve.critical_count", "error"),
        ("unknown_function(1)", "error"),
    ],
)
def test_statuses(source: str, expected: str) -> None:
    context = {"results": {"cve": {"critical_count": 0, "fixed_count": None}}}
    assert _status(source, context) == expected


def test_reads_and_missing_keys_are_reported() -> None:
    context = {"results": {"oci": {"platforms": [{"user": "root"}]}}}
    outcome = cel.evaluate(
        'results.oci.platforms[0].user != "root" || results.oci.platforms[1].user != ""',
        context,
    )
    assert outcome.status == "incomplete"
    assert outcome.missing == ("results.oci.platforms.1",)
    assert "results.oci.platforms.0.user" in outcome.read


def test_has_is_not_a_read() -> None:
    outcome = cel.evaluate("has(results.sbom)", {"results": {}})
    assert outcome.read == frozenset()


def test_comprehension_variables_are_not_roots() -> None:
    condition = cel.compile_condition(
        "criterion.params.labels.all(l, l in results.oci.labels)"
    )
    assert condition.roots == {"criterion", "results"}
    assert condition.paths == {
        "criterion.params.labels",
        "criterion.params.labels[*]",
        "results.oci.labels",
    }


def test_comprehension_variables_read_their_list_items() -> None:
    condition = cel.compile_condition(
        'results.cve.vulnerabilities.exists(v, v.Severity == "CRITICAL"'
        " && results.oci.platforms.exists(p, p.user == v.PkgName))"
        " && [1].all(n, n > 0)"
    )
    assert condition.paths == {
        "results.cve.vulnerabilities",
        "results.cve.vulnerabilities[*].Severity",
        "results.cve.vulnerabilities[*].PkgName",
        "results.oci.platforms",
        "results.oci.platforms[*].user",
    }


def test_a_name_bound_to_two_lists_is_not_checked() -> None:
    condition = cel.compile_condition(
        "results.a.x.exists(v, v.f) && results.b.y.exists(v, v.g)"
    )
    assert condition.paths == {"results.a.x", "results.b.y"}


def test_nested_comprehensions_rebind_through_their_lists() -> None:
    condition = cel.compile_condition(
        'results.a.targets.exists(t, t.items.exists(i, i.name == "x"))'
    )
    assert "results.a.targets[*].items[*].name" in condition.paths


def test_has_guards_a_read_inside_a_macro() -> None:
    vulns = [{"EPSS": 0.5}, {}]
    source = (
        "results.cve.vulnerabilities.filter(v, has(v.EPSS) && v.EPSS > 0.1).size() == 1"
    )
    assert _status(source, {"results": {"cve": {"vulnerabilities": vulns}}}) == "passed"


def test_splice_puts_expression_params_in_parentheses() -> None:
    spliced = cel.splice(
        "x.filter(v, ${criterion.params.where}).size() == 0",
        {"where": "v.a || v.b"},
        ["where"],
    )
    assert spliced == "x.filter(v, (v.a || v.b)).size() == 0"
    assert cel.splice("true", {}, None) == "true"
    for bad in (None, "  ", 3, "v.a)"):
        with pytest.raises(cel.ConditionSyntaxError):
            cel.splice("${criterion.params.where}", {"where": bad}, ["where"])


def test_rules_are_exposed_by_slug() -> None:
    rules = [{"slug": "age", "passed": True}, {"slug": "cve-critical", "passed": False}]
    source = 'rules.age.passed && !rules["cve-critical"].passed'
    assert _status(source, {"rules": rules}) == "passed"
    assert _status('"no-root" in rules', {"rules": rules}) == "failed"


def test_values_are_converted() -> None:
    when = datetime(2026, 1, 1, tzinfo=timezone.utc)
    context = {
        "t": when,
        "p": Path("/x"),
        "f": 1.5,
        "pair": ("a", "b"),
        "n": None,
    }
    assert _status('t == timestamp("2026-01-01T00:00:00Z")', context) == "passed"
    assert _status('p == "/x"', context) == "passed"
    assert _status("f > 1.0", context) == "passed"
    assert _status('pair[1] == "b"', context) == "passed"
    assert _status("n == null", context) == "incomplete"


def test_to_python_round_trip() -> None:
    value = {"a": [1, 2.5, True, "x", None], "b": {"c": 3}}
    assert cel.to_python(cel.to_cel(value)) == value


def test_mark_missing_outside_an_evaluation_is_harmless() -> None:
    cel.mark_missing(cel.to_cel([1], "results.x"), 0, "field")
    cel.mark_missing("not tracked", "field")


def test_a_function_that_raises_is_an_error() -> None:
    def boom(_value: object) -> object:
        raise RuntimeError("boom")

    cel.register_function("boom_for_test", boom)
    outcome = cel.evaluate("boom_for_test(1)", {})
    assert outcome.status == "error"
    assert outcome.error and "boom" in outcome.error


@pytest.mark.parametrize("source", ["", "   ", None, "1 +", "a = 1"])
def test_invalid_sources_raise(source: object) -> None:
    with pytest.raises(cel.ConditionSyntaxError):
        cel.Condition(source)  # type: ignore[arg-type]


def test_regis_functions_are_registered() -> None:
    assert {"days_until", "is_set", "is_url"} <= set(cel.function_names())
    assert "cve_count" not in cel.function_names()


def test_days_until() -> None:
    assert _status('days_until("2999-01-01") > 0', {}) == "passed"
    assert _status('days_until("not a date") > 0', {}) == "error"


# --------------------------------------------------------------------- load-time checks


@pytest.mark.parametrize(
    ("path", "error"),
    [
        ("results.cve.critical_count", None),
        ("results.cve[*]", None),
        ("results.oci.platforms.0.user", None),
        ("results.oci.platforms[*]", None),
        ("results.not_installed.x", None),
        ("results.cve", None),
        ("request.tag", None),
        ("results.cve.critical_cout", "results.cve has no field 'critical_cout'"),
        ("results.oci.platforms.0.usr", "results.oci.platforms.0 has no field 'usr'"),
    ],
)
def test_field_error(path: str, error: str | None) -> None:
    found = field_error(path)
    if error is None:
        assert found is None
    else:
        assert found is not None and found.startswith(error)


def test_open_objects_are_not_checked() -> None:
    # dockle's issues_by_level is a map: any level is accepted.
    assert field_error("results.dockle.issues_by_level.FATAL") is None
    assert field_error("results.document.sources.sla.facts.tier") is None


def test_condition_errors() -> None:
    assert condition_errors("results.cve.critical_count == 0") == []
    assert condition_errors("results.cve.critical_count ==") != []
    assert condition_errors({"var": "x"}) != []
    assert "critical_cout" in condition_errors("results.cve.critical_cout == 0")[0]


def test_every_condition_of_a_spec_is_found() -> None:
    spec = {
        "tiers": [{"condition": "a"}],
        "badges": [{"condition": "b"}],
        "links": [{"condition": "c"}],
        "presentation": {
            "templates": [{"condition": "d"}],
            "checklists": [{"items": [{"show_if": "e", "check_if": "f"}]}],
        },
    }
    assert [c for _, c in iter_conditions(spec)] == ["a", "b", "c", "d", "e", "f"]
    (error,) = playbook_errors({"badges": [{"condition": "results.cve.nope"}]})
    assert error.startswith("badges[0].condition: results.cve has no field 'nope'")


def test_every_shipped_criterion_compiles_and_reads_known_fields() -> None:
    from regis.core.domain.analyzers.discovery import discover_analyzers

    for template in get_criterion_templates(sorted(discover_analyzers())):
        names = template.get("expression_params")
        source = cel.splice(
            template["condition"], dict.fromkeys(names or [], "true"), names
        )
        assert condition_errors(source) == [], template["slug"]


def test_the_default_playbook_loads() -> None:
    import regis

    playbook = load_playbook(Path(regis.__file__).parent / "playbooks/default")
    assert playbook["tiers"][0]["condition"] == "rules_summary.score > 90"


def test_a_misspelt_field_fails_the_load(tmp_path: Path) -> None:
    playbook = tmp_path / "playbook.yaml"
    playbook.write_text(
        "apiVersion: regis.io/v1alpha1\n"
        "kind: Playbook\n"
        "metadata:\n"
        "  name: typo\n"
        "  labels: {app.kubernetes.io/version: 1.0.0}\n"
        "spec:\n"
        "  tiers:\n"
        "    - name: Gold\n"
        "      condition: results.cve.critical_cout == 0\n",
        encoding="utf-8",
    )
    with pytest.raises(jsonschema.ValidationError, match="critical_cout"):
        load_playbook(playbook)


def test_field_error_follows_refs_and_combinators(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from regis.core.domain.rules import check

    schema = {
        "type": "object",
        "properties": {
            "item": {"$ref": "#/$defs/item"},
            "either": {"anyOf": [{"$ref": "#/$defs/item"}, {"type": "string"}]},
            "mixed": {"allOf": [{"properties": {"a": {}}}, {"type": "object"}]},
            "map": {"type": "object", "additionalProperties": {"$ref": "#/$defs/item"}},
            "open": {"type": "object", "additionalProperties": True},
            "scalar": {"type": "string"},
        },
        "$defs": {"item": {"type": "object", "properties": {"name": {}}}},
    }
    monkeypatch.setattr(check, "_output_schema", lambda name: schema)

    assert field_error("results.x.item.name") is None
    assert "has no field 'nom'" in (field_error("results.x.item.nom") or "")
    assert field_error("results.x.either.name") is None
    assert field_error("results.x.mixed.anything") is None
    assert field_error("results.x.map.key.name") is None
    assert "no field 'nom'" in (field_error("results.x.map.key.nom") or "")
    assert field_error("results.x.open.anything.deeper") is None
    assert field_error("results.x.scalar.0") is None
    assert field_error("results.x.scalar.below") is None
