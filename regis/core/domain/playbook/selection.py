"""Which analyzers a playbook reads.

A playbook decides what is judged; this module derives from it what has to be
computed. It is pure: it takes loaded playbooks and returns analyzer names.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Mapping
from typing import Any

# ``results.<analyzer>`` as written in a JSON Logic ``var``, a ``${...}`` message
# or a ``{{ ... }}`` template.
_RESULTS_REF = re.compile(r"\bresults\.([A-Za-z0-9_-]+)")

# The provider of the criteria regis evaluates without any analyzer.
CORE_PROVIDER = "core"


def _strings(node: Any) -> Iterator[str]:
    """Yield every string of a nested structure, mapping keys included."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, Mapping):
        for key, value in node.items():
            yield from _strings(key)
            yield from _strings(value)
    elif isinstance(node, (list, tuple)):
        for item in node:
            yield from _strings(item)


def _referenced(node: Any) -> set[str]:
    """Return the analyzers named by a ``results.<name>`` reference in *node*."""
    names: set[str] = set()
    for text in _strings(node):
        names.update(_RESULTS_REF.findall(text))
    return names


def _rule_key(rule: Mapping[str, Any]) -> tuple[str | None, str | None]:
    """Return the ``(provider, slug)`` under which the evaluator files *rule*.

    Mirrors ``resolve_rules``: several entries can share a key, and the evaluator
    merges them into one rule. An entry without ``provider`` takes it from a
    dotted slug (``sbom.no-gpl``).
    """
    provider = rule.get("provider")
    template = rule.get("criterion") or rule.get("rule")
    slug = rule.get("slug")
    if provider and template:
        return str(provider), str(slug or template)
    rule_id = template or slug
    if not rule_id:
        return None, None
    if provider:
        return str(provider), str(rule_id)
    if "." in str(rule_id):
        dotted_provider, rest = str(rule_id).split(".", 1)
        return dotted_provider, rest
    return None, str(rule_id)


def analyzers_read_by(
    playbooks: Iterable[Mapping[str, Any]],
    criteria: Mapping[str, list[dict[str, Any]]] | None = None,
) -> set[str]:
    """Return the names of the analyzers that *playbooks* read.

    A playbook reads an analyzer when an enabled rule names it as ``provider``,
    when the criterion template that rule instantiates refers to
    ``results.<name>``, when any string of the playbook refers to
    ``results.<name>``, or when ``spec.analyzers`` lists it.

    Args:
        playbooks: Loaded playbooks, raw or normalized.
        criteria: Criterion templates of the known analyzers, by provider name.
            Lets a template that reads another analyzer's results pull it in.

    Returns:
        Analyzer names. They are not checked against the installed analyzers:
        a name nobody provides leaves its rules ``incomplete``.
    """
    templates = criteria or {}
    names: set[str] = set()
    for playbook in playbooks:
        spec = playbook.get("spec") or playbook
        rules = [r for r in spec.get("rules") or [] if isinstance(r, Mapping)]
        # A disabled rule is never evaluated, so what it reads does not count.
        # Entries that share a key are merged by the evaluator: one enabled entry
        # is enough for all of them to count, so the selection can only run more
        # than the evaluator reads, never less.
        live = {_rule_key(r) for r in rules if r.get("enable", True)}
        enabled = [r for r in rules if r.get("enable", True) or _rule_key(r) in live]
        rest = {k: v for k, v in spec.items() if k != "rules"}

        names.update(str(n) for n in spec.get("analyzers") or [])
        names |= _referenced(rest) | _referenced(enabled)
        for rule in enabled:
            provider = str(rule.get("provider") or _rule_key(rule)[0] or "")
            if not provider:
                continue
            names.add(provider)
            wanted = rule.get("criterion") or rule.get("rule")
            for template in templates.get(provider, []):
                if template.get("slug") == wanted:
                    names |= _referenced(template)
    names.discard(CORE_PROVIDER)
    return names
