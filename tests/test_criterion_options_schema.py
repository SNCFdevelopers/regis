"""Every criterion's options are described in the playbook schema, as its params are.

A criterion reads ``criterion.params``, which a playbook sets through ``options``. The
playbook schema describes them per criterion (``spec.rules[].allOf``), so a wrong or unknown
option is refused when the playbook loads, not halfway through an evaluation.
"""

from __future__ import annotations

import json
from importlib import resources
from typing import Any

import jsonschema
import pytest

from regis.core.domain.analyzers.discovery import discover_analyzers
from regis.core.domain.rules.evaluator import get_criterion_templates


def _options_by_criterion() -> dict[tuple[str, str], dict[str, Any]]:
    text = (
        resources.files("regis.schemas")
        .joinpath("playbook/v1alpha1/playbook.schema.json")
        .read_text(encoding="utf-8")
    )
    rules = json.loads(text)["properties"]["spec"]["properties"]["rules"]["items"]
    found = {}
    for branch in rules["allOf"]:
        when = branch["if"]["properties"]
        key = (when["provider"]["const"], when["criterion"]["const"])
        found[key] = branch["then"]["properties"]["options"]
    return found


OPTIONS = _options_by_criterion()
TEMPLATES = [
    t for t in get_criterion_templates(list(discover_analyzers())) if t.get("params")
]


@pytest.mark.parametrize(
    "template", TEMPLATES, ids=lambda t: f"{t['provider']}/{t['slug']}"
)
def test_every_param_is_a_described_option(template: dict[str, Any]) -> None:
    options = OPTIONS.get((template["provider"], template["slug"]))
    assert options is not None, "no options schema for this criterion"
    assert options.get("additionalProperties") is False
    # A CEL expression param (cve-matching's `where`) has no default.
    expressions = dict.fromkeys(template.get("expression_params") or [], "true")
    assert set(options["properties"]) == set(template["params"]) | set(expressions)
    # the criterion's own defaults are valid options
    jsonschema.Draft202012Validator(options).validate(
        {**template["params"], **expressions}
    )


def test_no_options_schema_for_a_criterion_that_does_not_exist() -> None:
    known = {(t["provider"], t["slug"]) for t in TEMPLATES}
    assert set(OPTIONS) <= known
