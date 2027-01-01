"""The conclusion of a playbook: is the image accepted?

A playbook marks the tiers that accept an image (``accepts: true``). The
conclusion then answers for every reader, who needs no tier name:

- ``accepted``: the evaluation is complete and the tier reached accepts;
- ``refused``: the evaluation is complete and no accepting tier is reached, or a
  critical rule failed and the tier reached does not accept;
- ``inconclusive``: the evaluation is not complete, and nothing certain refuses.

An evaluation is not complete when a critical rule is ``incomplete``, when a
rule of any level is in ``error`` (the playbook is wrong, as for ``--fail``), or
when the condition of a tier could not be computed on the way to the tier
reached: that tier might have been the one.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from typing import Any

ACCEPTED = "accepted"
REFUSED = "refused"
INCONCLUSIVE = "inconclusive"


def _is_critical(rule: Mapping[str, Any]) -> bool:
    return str(rule.get("level")).lower() == "critical"


def _unfinished(rule: Mapping[str, Any]) -> bool:
    status = rule.get("status")
    return status == "error" or (status == "incomplete" and _is_critical(rule))


def conclude(
    tiers: Iterable[Mapping[str, Any]],
    rules: Collection[Mapping[str, Any]],
    *,
    reached: Mapping[str, Any] | None,
    undecided: bool,
) -> str | None:
    """Return the conclusion, or ``None`` when no tier of the playbook accepts.

    Args:
        tiers: The tiers the playbook declares.
        rules: The evaluated rules.
        reached: The tier the image reached, if any.
        undecided: Whether a tier condition read before *reached* was settled
            could not be computed.
    """
    if not any(tier.get("accepts") for tier in tiers):
        return None
    if (
        reached
        and not reached.get("accepts")
        and any(r.get("status") == "failed" and _is_critical(r) for r in rules)
    ):
        # A certain failure on a tier that refuses: what is unfinished cannot hide it.
        return REFUSED
    if undecided or any(_unfinished(rule) for rule in rules):
        return INCONCLUSIVE
    return ACCEPTED if reached and reached.get("accepts") else REFUSED
