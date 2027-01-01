"""Report rendering and writing helpers."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import click

from regis.core.domain.errors import PlaybookError
from regis.core.model.report import REPORT_SCHEMA_VERSION  # re-export for back-compat

__all__ = ["REPORT_SCHEMA_VERSION"]

logger = logging.getLogger(__name__)


def format_output_path(template: str, report: dict[str, Any], fmt: str) -> Path:
    """Format an output path template using data from the report."""
    req = report.get("request", {})
    scorecards = report.get("scorecards", [])
    sc = report.get("scorecard") or (scorecards[0] if scorecards else {})

    repo = req.get("repository", "unknown").replace("/", "-").replace(":", "-")

    ts_str = req.get("timestamp", "")
    try:
        ts = datetime.fromisoformat(ts_str)
        timestamp = ts.strftime("%Y%m%d-%H%M%S")
    except (ValueError, TypeError):
        timestamp = ts_str.replace(":", "-")

    context = {
        "repository": repo,
        "tag": req.get("tag", "latest"),
        "digest": req.get("digest", req.get("tag", "latest")),
        "registry": req.get("registry", "unknown"),
        "timestamp": timestamp,
        "format": fmt,
        "level": sc.get("level", "none"),
        "score": sc.get("score", 0),
    }

    try:
        resolved = template.format(**context)
    except KeyError as exc:
        logger.warning(f"Could not format output path '{template}': missing key {exc}")
        resolved = template

    return Path(resolved)


def _quiet() -> bool:
    """Return True when --quiet was set on the current Click context."""
    ctx = click.get_current_context(silent=True)
    return bool(ctx and ctx.obj and ctx.obj.get("quiet"))


def _echo_info(msg: str, **kwargs) -> None:
    """click.echo wrapper that respects the active --quiet flag."""
    if not _quiet():
        click.echo(msg, **kwargs)


def _echo_progress(msg: str) -> None:
    """Progress sink for the core playbook runner — echoes to stderr."""
    _echo_info(msg, err=True)


def set_nested_value(d: dict[str, Any], dot_key: str, value: Any) -> None:
    """Set a value in a nested dictionary using dot notation for keys."""
    keys = dot_key.split(".")
    for key in keys[:-1]:
        if key not in d or not isinstance(d[key], dict):
            d[key] = {}
        d = d[key]
    d[keys[-1]] = value


def run_playbooks(
    playbook_paths: tuple[str, ...],
    analysis_report: dict[str, Any],
    formats: list[str],
) -> dict[str, Any]:
    """Load and evaluate playbooks against an analysis report.

    Delegates to the click-free core implementation and translates
    :class:`~regis.core.domain.errors.PlaybookError` into
    ``click.ClickException`` at the CLI boundary.
    """
    from regis.core.application.playbook_runner import run_playbooks as _core_run

    try:
        return _core_run(
            playbook_paths,
            analysis_report,
            on_progress=_echo_progress,
        )
    except PlaybookError as exc:
        raise click.ClickException(str(exc)) from exc


def ensure_schema_version(report: dict[str, Any]) -> dict[str, Any]:
    """Stamp `schemaVersion` on a report if absent. Backfills legacy reports.

    Mutates `report` in place and returns it. Existing values are preserved so a
    future report carrying a higher version is never silently downgraded.
    """
    report.setdefault("schemaVersion", REPORT_SCHEMA_VERSION)
    return report


def validate_report(report: dict[str, Any]) -> None:
    """Validate a final report against its schema.

    Delegates to the click-free core implementation and translates
    :class:`~regis.core.domain.errors.PlaybookError` into
    ``click.ClickException`` at the CLI boundary.
    """
    from regis.core.application.playbook_runner import validate_report as _core_validate

    try:
        _core_validate(report)
    except PlaybookError as exc:
        raise click.ClickException(str(exc)) from exc


def _verdict_markdown(report: dict[str, Any]) -> list[str]:
    """Render the verdict header (tier · score · conclusion, badges, failed rules) as md lines."""
    from regis.core.domain.playbook.verdict import (
        badge_emoji,
        build_verdict,
        format_counts,
        headline,
    )

    v = build_verdict(report)
    if not v.evaluated:
        return []

    lines = [f"## {headline(v.tier, v.tier_icon, v.score, v.conclusion)}", ""]
    lines += [f"**{format_counts(v)}**", ""]

    if v.badges:
        lines += [" · ".join(f"{badge_emoji(b.klass)} {b.label}" for b in v.badges), ""]

    if v.failures or v.incompletes or v.errors:

        def _cell(value: str) -> str:
            # Rule messages are free-form interpolated text; escape pipes and
            # collapse newlines so a row never breaks the table.
            return value.replace("|", "\\|").replace("\n", " ")

        lines += ["| | Rule | Level | Result |", "| --- | --- | --- | --- |"]
        for f in v.failures:
            lines.append(
                f"| ✗ | {_cell(f.slug)} | {_cell(f.level)} | {_cell(f.message)} |"
            )
        for i in v.incompletes:
            lines.append(
                f"| ⚠ | {_cell(i.slug)} | {_cell(i.level)} | {_cell(i.message)} |"
            )
        for e in v.errors:
            lines.append(
                f"| ‼ | {_cell(e.slug)} | {_cell(e.level)} | {_cell(e.message)} |"
            )
        lines.append("")

    return lines


def _cve_markdown(report: dict[str, Any]) -> list[str]:
    """Render the CVE triage view (fix state, KEV, EPSS, no CVE id) as md lines."""
    from regis.core.domain.cve_signals import cve_signals

    result = (report.get("results") or {}).get("cve")
    if not isinstance(result, dict) or "error" in result:
        return []
    signals = cve_signals(result)
    if signals.empty:
        return []
    lines = ["## Vulnerability triage", ""]
    lines += ["| Fix state | Matches |", "| --- | --- |"]
    lines += [f"| {state} | {n} |" for state, n in signals.fix_states.items()]
    lines.append("")
    if signals.known_exploited:
        lines += ["**Known exploited (CISA KEV):**", ""]
        lines += [
            f"- {k['id']} in {k['package']}"
            + (f", listed {k['date_added']}" if k["date_added"] else "")
            for k in signals.known_exploited
        ]
    else:
        lines.append("**Known exploited (CISA KEV):** none.")
    lines.append("")
    if signals.top_epss:
        lines += ["**Most likely exploited (EPSS):**", ""]
        lines += [
            f"- {e['id']} in {e['package']}: {e['epss']:.1%}"
            + (
                f" (percentile {e['percentile']:.0%})"
                if isinstance(e["percentile"], (int, float))
                else ""
            )
            for e in signals.top_epss
        ]
        lines.append("")
    if signals.without_cve_id:
        lines.append(
            f"**Without a CVE identifier ({len(signals.without_cve_id)}), never in "
            "CISA KEV:** " + ", ".join(signals.without_cve_id)
        )
        lines.append("")
    if signals.set_aside:
        lines += [f"**Set aside by OpenVEX ({len(signals.set_aside)}):**", ""]
        lines += [
            f"- {v['id']} in {v['package']}: {v['status']}"
            + (f" ({v['reason']})" if v["reason"] else "")
            + f", from {v['source']}"
            for v in signals.set_aside
        ]
        lines.append("")
    return lines


def _render_markdown(report: dict[str, Any]) -> str:
    """Render a Markdown summary from a regis report dict."""
    request = report.get("request", {})
    image_ref = request.get("image_ref") or (
        f"{request.get('registry', '')}/{request.get('repository', '')}:{request.get('tag', '')}"
    )
    lines: list[str] = [f"# {image_ref}", ""]
    lines += _verdict_markdown(report)

    timestamp = request.get("timestamp") or report.get("timestamp")
    if timestamp:
        lines += [f"**Analysis date:** {timestamp}", ""]

    playbooks = report.get("playbooks", [])
    if playbooks:
        lines += ["## Playbook results", ""]
        lines += ["| Playbook | Verdict | Failing rules |", "| --- | --- | --- |"]
        from regis.core.domain.playbook.verdict import headline

        for pb in playbooks:
            # Keys written by the playbook engine (core/domain/playbook/evaluator.py).
            name = pb.get("playbook_name", "")
            verdict = headline(
                pb.get("tier"),
                pb.get("tier_icon"),
                pb.get("score", 0),
                pb.get("conclusion"),
            )
            failing = sum(
                1
                for r in pb.get("rules") or []
                if not r.get("passed")
                and r.get("status") not in ("incomplete", "error")
            )
            lines.append(f"| {name} | {verdict} | {failing} |")
        lines.append("")

    lines += _cve_markdown(report)
    return "\n".join(lines)
