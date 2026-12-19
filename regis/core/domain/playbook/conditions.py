"""Playbook-level conditions: tiers, badges, links, checklist items, templates.

A condition is a CEL expression (see :mod:`regis.core.domain.rules.cel`)
evaluated against the full evaluation context: the report, the evaluated
``rules`` (a map by slug) and ``rules_summary``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from regis.core.domain.rules import cel

logger = logging.getLogger(__name__)


@dataclass
class ConditionResult:
    """Result of a condition evaluation."""

    passed: bool
    incomplete: bool
    error: str | None = None

    @property
    def holds(self) -> bool:
        """True only when the condition was computed and is true."""
        return self.passed and not self.incomplete and self.error is None


def evaluate_condition(
    condition: Any,
    context: dict[str, Any],
    *,
    label: str = "unknown",
) -> ConditionResult | None:
    """Evaluate a CEL condition with missing-data tracking.

    Args:
        condition: A CEL expression, or ``None`` / empty to skip.
        context:   The data context to evaluate against (plain Python values).
        label:     A human-readable label used in warning log messages.

    Returns:
        ``None`` if *condition* is absent (caller should not filter).
        A ``ConditionResult`` otherwise: a condition that read missing data is
        ``incomplete``; one that could not be computed carries ``error``.
    """
    if not condition:
        return None
    try:
        outcome = cel.evaluate(condition, context)
    except cel.ConditionSyntaxError as exc:
        outcome = cel.Outcome(cel.ERROR, error=str(exc))
    if outcome.status == cel.ERROR:
        logger.warning("Condition error for '%s': %s", label, outcome.error)
    return ConditionResult(
        passed=outcome.passed,
        incomplete=outcome.status == cel.INCOMPLETE,
        error=outcome.error,
    )
