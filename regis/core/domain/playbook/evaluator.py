"""Playbook evaluation orchestrator.

The ``evaluate`` function is the main entry point. It:
1. Builds the evaluation context from the analysis report.
2. Evaluates the playbook's declared rules.
3. Assembles the result dict.
4. Resolves the tier and the conclusion, badges, links, and presentation directives.
"""

from __future__ import annotations

import logging
from typing import Any

from regis.core.domain.playbook.conclusion import INCONCLUSIVE, conclude
from regis.core.domain.playbook.conditions import evaluate_condition
from regis.core.domain.playbook.context import NamedList
from regis.core.domain.playbook.presentation import resolve_presentation
from regis.core.domain.playbook.templates import _resolve_template, format_key_paths
from regis.core.domain.rules.evaluator import evaluate_rules

logger = logging.getLogger(__name__)


def _resolve_links(
    playbook: dict[str, Any],
    result: dict[str, Any],
    full_context: dict[str, Any],
    report: dict[str, Any],
) -> None:
    """Resolve playbook-level links and attach them to *result*."""
    resolved_links = []
    for link_def in playbook.get("links", []):
        if not isinstance(link_def, dict):
            continue

        condition = link_def.get("condition")
        if condition:
            shown = evaluate_condition(
                condition, full_context, label=str(link_def.get("label"))
            )
            if shown is not None and not shown.holds:
                continue

        url_tmpl = link_def.get("url")
        if not isinstance(url_tmpl, str):
            continue

        try:
            if "{{" in url_tmpl or "{%" in url_tmpl:
                url = _resolve_template(
                    url_tmpl, full_context, nested_context=full_context
                )
            else:
                url = format_key_paths(url_tmpl, report)

            if url:
                resolved_links.append({"label": link_def.get("label", ""), "url": url})
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Could not resolve link '%s': %s", link_def.get("label"), exc
            )

    if resolved_links:
        result["links"] = resolved_links


def evaluate(
    playbook: dict[str, Any],
    report: dict[str, Any],
    source_name: str | None = None,
) -> dict[str, Any]:
    """Evaluate a playbook against an analysis report.

    Returns a result dict with:
    - ``playbook_name``  — name of the playbook
    - ``rules``          — per-rule evaluation results
    - ``score``          — overall percentage of rules passed (0–100)
    - ``conclusion``     — accepted, refused or inconclusive, when a tier accepts
    """
    # 0. Evaluate the playbook's declared rules (resolved against the criterion catalogue)
    rules_results = evaluate_rules(report, playbook)

    # Rule results are read by conditions and templates (via dots), from a copy: the
    # caller's report stays as it was, so one playbook never sees another's rules.
    # NamedList allows lookup by slug (e.g. rules.cve-no-critical.passed)
    report = {
        **report,
        "rules": NamedList(rules_results["rules"]),
        "rules_summary": {
            "score": rules_results["score"],
            "total": rules_results["all_rules"],
            "passed": rules_results["passed_rules"],
            "by_tag": rules_results["by_tag"],
        },
    }

    result: dict[str, Any] = {
        "playbook_name": playbook.get("name", "unnamed"),
        "playbook_version": playbook.get("version"),
        "api_version": playbook.get("apiVersion"),
        "score": rules_results["score"],
        "rules": report["rules"],
        "rules_summary": report["rules_summary"],
        "slug": playbook.get("slug"),
        "ruleset_hash": rules_results["ruleset_hash"],
    }
    if playbook.get("source"):
        result["source"] = playbook["source"]

    # Build the full context that includes the evaluation result itself (for badges
    # and links that reference playbook-level scores).
    full_context: dict[str, Any] = {
        **report,
        **result,
        "playbook": result,
        "playbooks": [result],
        "score": result.get("score", 0),
    }

    # Resolve tiers
    tiers = playbook.get("tiers") or []
    reached = None
    undecided = []
    for tier in tiers:
        outcome = evaluate_condition(
            tier.get("condition"), full_context, label=f"tier {tier.get('name')}"
        )
        if outcome is None:
            continue
        if outcome.holds:
            reached = tier
            result["tier"] = tier.get("name")
            result["tier_icon"] = tier.get("icon")
            if tier.get("id"):
                result["tier_id"] = tier["id"]
            break
        if outcome.incomplete or outcome.error is not None:
            undecided.append(tier.get("name"))

    conclusion = conclude(
        tiers, result["rules"], reached=reached, undecided=bool(undecided)
    )
    if conclusion:
        result["conclusion"] = conclusion
        if undecided and conclusion == INCONCLUSIVE:
            logger.warning(
                "No conclusion on the image: could not compute the condition of tier %s",
                ", ".join(f"'{name}'" for name in undecided),
            )

    # Resolve badges
    badges = playbook.get("badges", [])
    if badges:
        resolved_badges = []
        import re

        from regis.core.domain.playbook.templates import _resolve_path

        # Regex for ${var.path} interpolation
        interp_re = re.compile(r"\$\{([^}]+)\}")

        def interpolate(tmpl: str, ctx: dict[str, Any]) -> str:
            def _repl(m: re.Match[str]) -> str:
                path = m.group(1).strip()
                val = _resolve_path(path, ctx)
                return str(val) if val is not None else m.group(0)

            return interp_re.sub(_repl, tmpl)

        for badge_def in badges:
            condition = badge_def.get("condition")
            if condition:
                shown = evaluate_condition(
                    condition, full_context, label=f"badge {badge_def.get('slug')}"
                )
                if shown is not None and not shown.holds:
                    continue

            scope = badge_def.get("scope", "")
            value_tmpl = badge_def.get("value")
            resolved_value = (
                interpolate(value_tmpl, full_context) if value_tmpl else None
            )

            badge_res = {
                "slug": badge_def.get("slug"),
                "scope": scope,
                "value": resolved_value,
                "class": badge_def.get("class", "information"),
            }
            if badge_res["value"]:
                badge_res["label"] = f"{scope}: {badge_res['value']}"
            else:
                badge_res["label"] = scope

            resolved_badges.append(badge_res)
        result["badges"] = resolved_badges

    # Resolve sidebar, links, and presentation directives
    sidebar = playbook.get("sidebar")
    if sidebar:
        result["sidebar"] = sidebar

    _resolve_links(playbook, result, full_context, report)
    result.update(resolve_presentation(playbook, full_context))

    if source_name:
        result["_meta"] = {"source_name": source_name}

    return result
