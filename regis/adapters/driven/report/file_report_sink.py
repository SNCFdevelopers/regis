"""FileReportSink — ReportSink that writes report files to disk."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import click

from regis.core.model.report import Report
from regis.core.ports.report_sink import ReportSink
from regis.utils.report import _echo_info, _render_markdown, format_output_path


def write_report(
    dir_tmpl: str,
    file_tmpl: str,
    report: dict[str, Any],
    fmt: str,
    rendered: str,
) -> Path:
    """Write the rendered report to disk (or a cwd fallback); return the path written."""
    out_dir = format_output_path(dir_tmpl, report, fmt)
    out_file = format_output_path(file_tmpl, report, fmt)
    out_path = (out_dir / out_file).resolve()

    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        _echo_info(f"  Report ({fmt}) written to {out_path}", err=True)
        return out_path
    except PermissionError as exc:
        fallback_path = Path.cwd() / f"report.{fmt}"
        # Permission warning is non-fatal but actionable — keep it visible.
        click.echo(
            f"  Warning: Failed to write to {out_path} ({exc}). Trying fallback to {fallback_path}",
            err=True,
        )
        try:
            fallback_path.write_text(rendered, encoding="utf-8")
            _echo_info(f"  Report ({fmt}) written to {fallback_path}", err=True)
            return fallback_path
        except PermissionError as inner_exc:
            raise click.ClickException(
                f"Failed to write report: Permission denied for both {out_path} and fallback."
            ) from inner_exc


def render_and_save_reports(
    report: dict[str, Any],
    formats: list[str],
    output_template: str | None,
    output_dir_template: str | None,
    theme: str,
    pretty: bool,
    sections: str = "all",
) -> list[Path]:
    """Render and save reports in requested formats; return the written paths."""
    paths: list[Path] = []
    for fmt in formats:
        if fmt == "html":
            from regis.adapters.driven.report.html import render_html_single

            rendered = render_html_single(report, sections=sections)
            file_tmpl = output_template or "report.html"
            paths.append(
                write_report(
                    dir_tmpl=output_dir_template or ".",
                    file_tmpl=file_tmpl,
                    report=report,
                    fmt=fmt,
                    rendered=rendered,
                )
            )
        elif fmt == "md":
            rendered = _render_markdown(report)
            file_tmpl = output_template or "report.md"
            paths.append(
                write_report(
                    dir_tmpl=output_dir_template or ".",
                    file_tmpl=file_tmpl,
                    report=report,
                    fmt=fmt,
                    rendered=rendered,
                )
            )
        elif fmt == "sarif":
            from regis.adapters.driven.report.sarif import render_sarif

            rendered = render_sarif(report)
            file_tmpl = output_template or "report.sarif"
            paths.append(
                write_report(
                    dir_tmpl=output_dir_template or ".",
                    file_tmpl=file_tmpl,
                    report=report,
                    fmt=fmt,
                    rendered=rendered,
                )
            )
        else:
            indent = 2 if pretty else None
            rendered = json.dumps(report, indent=indent, ensure_ascii=False)
            file_tmpl = output_template or f"report.{fmt}"
            paths.append(
                write_report(
                    dir_tmpl=output_dir_template or ".",
                    file_tmpl=file_tmpl,
                    report=report,
                    fmt=fmt,
                    rendered=rendered,
                )
            )
    return paths


class FileReportSink(ReportSink):
    """Writes the report in the requested formats to a configured destination.

    Cookiecutter presentation templates are a separate concern
    (:class:`~regis.adapters.driven.report.presentation_renderer.CookiecutterPresentationRenderer`).
    """

    def __init__(
        self,
        *,
        output_dir_template: str,
        output_template: str | None = None,
        theme: str = "default",
        pretty: bool = True,
        sections: str = "all",
    ) -> None:
        self._output_dir_template = output_dir_template
        self._output_template = output_template
        self._theme = theme
        self._pretty = pretty
        self._sections = sections

    def emit(self, report: Report, *, formats: Sequence[str]) -> list[Path]:
        return render_and_save_reports(
            report.payload,
            list(formats),
            self._output_template,
            self._output_dir_template,
            self._theme,
            self._pretty,
            sections=self._sections,
        )
