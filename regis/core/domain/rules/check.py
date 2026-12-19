"""Check a playbook's conditions when it loads, before any image is judged.

Every condition is compiled, and every ``results.<analyzer>.<field>`` it reads
is walked through that analyzer's output schema: a misspelt field fails the
load instead of leaving a rule ``incomplete`` on every image.

What is not checked: an analyzer that is not installed (a playbook may name
one, its rules are then ``incomplete``, local ADR 0015), a field below an open
object, and types (a type error is a condition ``error`` at evaluation time).
"""

from __future__ import annotations

import functools
import json
from collections.abc import Iterator, Mapping
from importlib import resources
from typing import Any

from regis.core.domain.rules import cel


def iter_conditions(spec: Mapping[str, Any]) -> Iterator[tuple[str, Any]]:
    """Yield ``(where, condition)`` for every condition of a playbook ``spec``."""
    for i, tier in enumerate(spec.get("tiers") or []):
        yield f"tiers[{i}].condition", tier.get("condition")
    for i, badge in enumerate(spec.get("badges") or []):
        yield f"badges[{i}].condition", badge.get("condition")
    for i, link in enumerate(spec.get("links") or []):
        yield f"links[{i}].condition", link.get("condition")
    presentation = spec.get("presentation") or {}
    for i, template in enumerate(presentation.get("templates") or []):
        yield f"presentation.templates[{i}].condition", template.get("condition")
    for i, checklist in enumerate(presentation.get("checklists") or []):
        for j, item in enumerate(checklist.get("items") or []):
            where = f"presentation.checklists[{i}].items[{j}]"
            yield f"{where}.show_if", item.get("show_if")
            yield f"{where}.check_if", item.get("check_if")


def condition_errors(source: Any) -> list[str]:
    """Why *source* is not a valid condition; empty when it is."""
    try:
        condition = cel.compile_condition(source)
    except (cel.ConditionSyntaxError, TypeError) as exc:
        return [str(exc)]
    return [error for path in sorted(condition.paths) if (error := field_error(path))]


def playbook_errors(spec: Mapping[str, Any]) -> list[str]:
    """Every condition error of a playbook ``spec``, prefixed with where it is."""
    return [
        f"{where}: {error}"
        for where, source in iter_conditions(spec)
        if source is not None
        for error in condition_errors(source)
    ]


def field_error(path: str) -> str | None:
    """Why ``results.<analyzer>.<...>`` names no field of that analyzer's output."""
    parts = path.replace(cel.DYNAMIC, "." + cel.DYNAMIC).split(".")
    if parts[0] != "results" or len(parts) < 3:
        return None
    root = _output_schema(parts[1])
    if root is None:
        return None
    node: Any = root
    for depth, part in enumerate(parts[2:], start=2):
        node = _deref(root, node)
        if part == cel.DYNAMIC or part.isdigit():
            node = node.get("items") or _open(node)
            if node is None:
                return None
            continue
        properties = _properties(root, node)
        if properties is None:
            node = _open(node)
            if node is None:
                return None
            continue
        if part not in properties:
            known = ", ".join(sorted(properties))
            return f"{'.'.join(parts[:depth])} has no field '{part}' (known: {known})"
        node = properties[part]
    return None


@functools.lru_cache(maxsize=None)
def _output_schema(analyzer: str) -> dict[str, Any] | None:
    from regis.core.domain.analyzers.discovery import discover_analyzers

    cls = discover_analyzers().get(analyzer)
    if cls is None or not cls.schema_file:
        return None
    text = resources.files("regis.schemas").joinpath(cls.schema_file).read_text("utf-8")
    schema: dict[str, Any] = json.loads(text)
    return schema


def _deref(root: dict[str, Any], node: Any) -> Any:
    while isinstance(node, dict) and str(node.get("$ref", "")).startswith("#/"):
        target: Any = root
        for key in node["$ref"][2:].split("/"):
            target = target[key]
        node = target
    return node


def _properties(root: dict[str, Any], node: Any) -> dict[str, Any] | None:
    """The declared properties of *node*, merged across ``allOf``/``anyOf``/``oneOf``."""
    if not isinstance(node, dict):
        return None
    merged: dict[str, Any] = dict(node.get("properties") or {})
    for keyword in ("allOf", "anyOf", "oneOf"):
        for branch in node.get(keyword) or []:
            sub = _properties(root, _deref(root, branch))
            if sub is None:
                return None
            merged.update(sub)
    if not merged and "properties" not in node:
        return None
    if (
        node.get("additionalProperties") not in (None, False)
        or "patternProperties" in node
    ):
        return None
    return merged


def _open(node: Any) -> Any:
    """The schema of the values of an open object, or ``None`` when unknown."""
    if not isinstance(node, dict):
        return None
    extra = node.get("additionalProperties")
    if isinstance(extra, dict):
        return extra
    return None
