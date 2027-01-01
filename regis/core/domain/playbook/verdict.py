"""Shared verdict model for human-facing `regis analyze` output.

A single normalization point (`build_verdict`) feeds three thin renderers
(terminal, markdown, HTML) so a given tier renders identically everywhere.
Pure: no I/O, no click, no Jinja.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# --- Mapping tables (single source of truth) ---

TIER_FALLBACK_ICON = "🏷️"  # tier defined without a declared icon
TIER_NONE_LABEL = "⚪ Unrated"  # no tier condition matched

# Badge `class` is a fixed engine enum (not user-defined).
CLASS_EMOJI = {"error": "🟥", "warning": "🟧", "success": "🟩"}
# Rule `level` is a fixed engine enum.
LEVEL_EMOJI = {"critical": "🟥", "warning": "🟧", "info": "🟦"}
# click text colours (click has no orange; warning text falls back to yellow,
# the orange square emoji carries the medal-disambiguation).
LEVEL_STYLE = {"critical": "red", "warning": "yellow", "info": "blue"}

_SEVERITY_ORDER = {"critical": 0, "warning": 1, "info": 2}


@dataclass(frozen=True)
class RuleLine:
    slug: str
    level: str
    message: str
    analyzers: list[str] = field(default_factory=list)
    description: str = ""
    observed: dict[str, Any] = field(default_factory=dict)
    threshold: dict[str, Any] = field(default_factory=dict)
    missing_keys: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class VerdictBadge:
    label: str
    klass: str


@dataclass(frozen=True)
class Verdict:
    evaluated: bool
    tier: str | None
    tier_icon: str | None
    score: int
    total: int
    passed: int
    failed: int
    incomplete: int
    worst_level: str | None
    badges: list[VerdictBadge] = field(default_factory=list)
    failures: list[RuleLine] = field(default_factory=list)
    incompletes: list[RuleLine] = field(default_factory=list)
    #: Rules whose condition could not be computed: a playbook error.
    errors: list[RuleLine] = field(default_factory=list)
    #: accepted, refused or inconclusive; None when no tier of the playbook accepts.
    conclusion: str | None = None
    playbook_name: str | None = None
    playbook_version: str | None = None
    ruleset_hash: str | None = None


def tier_label(tier: str | None, icon: str | None) -> str:
    """Render the tier headline label, e.g. '🥇 Gold' / '🏷️ Custom' / '⚪ Unrated'."""
    if not tier:
        return TIER_NONE_LABEL
    return f"{icon or TIER_FALLBACK_ICON} {tier}"


def headline(
    tier: str | None, icon: str | None, score: int, conclusion: str | None
) -> str:
    """Render the verdict headline, e.g. '🥇 Gold · 95/100 · accepted'."""
    line = f"{tier_label(tier, icon)} · {score}/100"
    return f"{line} · {conclusion}" if conclusion else line


def badge_emoji(klass: str) -> str:
    """Emoji for a badge `class`; empty string for unknown/neutral classes."""
    return CLASS_EMOJI.get(klass, "")


def level_emoji(level: str | None) -> str:
    """Emoji for a rule `level`; empty string when unknown/None."""
    return LEVEL_EMOJI.get(str(level).lower(), "") if level else ""


def format_counts(v: Verdict) -> str:
    """Render the verdict counts line in English, shared by every surface.

    e.g. "17/20 rules · 2 failed · 1 incomplete · 1 error · worst: 🟥 critical"
    or   "20/20 rules · all pass ✓".
    User-facing output is English regardless of conversation language.
    """
    counts = f"{v.passed}/{v.total} rules"
    if v.failed == 0 and v.incomplete == 0 and not v.errors:
        return counts + " · all pass ✓"
    if v.failed:
        counts += f" · {v.failed} failed"
    if v.incomplete:
        counts += f" · {v.incomplete} incomplete"
    if v.errors:
        counts += f" · {len(v.errors)} error{'s' if len(v.errors) > 1 else ''}"
    if v.worst_level:
        counts += f" · worst: {level_emoji(v.worst_level)} {v.worst_level}"
    return counts


def _source(final_report: dict[str, Any]) -> dict[str, Any] | None:
    """Pick the playbook result to render: the first one, if any."""
    return next(iter(final_report.get("playbooks") or []), None)


def build_verdict(final_report: dict[str, Any]) -> Verdict:
    """Normalize a final report into a render-ready Verdict."""
    src = _source(final_report)
    if src is None:
        return Verdict(
            evaluated=False,
            tier=None,
            tier_icon=None,
            score=0,
            total=0,
            passed=0,
            failed=0,
            incomplete=0,
            worst_level=None,
        )

    rules = list(src.get("rules") or [])
    passed = [r for r in rules if r.get("passed")]
    failed = [
        r
        for r in rules
        if not r.get("passed") and r.get("status") not in ("incomplete", "error")
    ]
    incomplete = [r for r in rules if r.get("status") == "incomplete"]
    errored = [r for r in rules if r.get("status") == "error"]

    worst_level = None
    if failed:
        worst_level = min(
            (str(r.get("level") or "info").lower() for r in failed),
            key=lambda lv: _SEVERITY_ORDER.get(lv, 99),
        )

    badges = [
        VerdictBadge(label=b.get("name", ""), klass=b.get("class", ""))
        for b in (src.get("badge_labels") or [])
    ]

    def _line(r: dict[str, Any]) -> RuleLine:
        return RuleLine(
            slug=r.get("slug", "unknown"),
            level=str(r.get("level") or "info").lower(),
            message=r.get("message", ""),
            analyzers=list(r.get("analyzers") or []),
            description=r.get("description", ""),
            observed=dict(r.get("observed") or {}),
            threshold=dict(r.get("threshold") or {}),
            missing_keys=list(r.get("missing_keys") or []),
        )

    summary = src.get("rules_summary") or {}
    raw_total = summary.get("total", len(rules))
    total_count = (
        len(raw_total) if isinstance(raw_total, (list, tuple)) else int(raw_total)
    )
    return Verdict(
        evaluated=True,
        tier=src.get("tier"),
        tier_icon=src.get("tier_icon"),
        score=int(summary.get("score", 0)),
        total=total_count,
        passed=len(passed),
        failed=len(failed),
        incomplete=len(incomplete),
        worst_level=worst_level,
        badges=badges,
        failures=[_line(r) for r in failed],
        incompletes=[_line(r) for r in incomplete],
        errors=[_line(r) for r in errored],
        conclusion=src.get("conclusion"),
        playbook_name=src.get("playbook_name"),
        playbook_version=src.get("playbook_version"),
        ruleset_hash=src.get("ruleset_hash"),
    )
