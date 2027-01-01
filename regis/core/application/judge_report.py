"""JudgeReport — the one path from a report to an emitted verdict.

A fresh analysis, ``--rerun``, ``--cache`` and ``regis evaluate`` each supply a
report; this use-case judges it against the playbooks, validates it and emits it.
The same results and playbooks therefore give the same verdict on every path.

Layering: this module imports ``regis.core.*`` only and never imports ``click``.
The CLI adapter supplies the report and turns the outcome into an exit code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from regis.core.application.playbook_runner import run_playbooks, validate_report
from regis.core.domain.rules.breach import breached_slugs
from regis.core.model.report import Report
from regis.core.ports.presentation_renderer import PresentationRenderer
from regis.core.ports.report_sink import ReportSink


@dataclass(frozen=True)
class Breach:
    """A rule that a playbook holds breached."""

    playbook: str
    slug: str


@dataclass(frozen=True)
class JudgedReport:
    """A report with its verdict: validated, and already emitted."""

    report: dict[str, Any]

    def breaches(self, fail_level: str) -> list[Breach]:
        """Return the rules breached at or above *fail_level*, in every playbook."""
        return [
            Breach(str(playbook.get("playbook_name", "")), slug)
            for playbook in self.report.get("playbooks") or []
            for slug in breached_slugs(playbook.get("rules") or [], fail_level)
        ]


class JudgeReport:
    """Judge a report against playbooks, validate it and emit it."""

    def __init__(self, *, sink: ReportSink, presentation: PresentationRenderer) -> None:
        self._sink = sink
        self._presentation = presentation

    def run(
        self,
        report: Mapping[str, Any],
        playbooks: Mapping[str, dict[str, Any]],
        *,
        formats: Sequence[str],
        list_rules: bool = False,
        on_progress: Callable[[str], None] | None = None,
    ) -> JudgedReport:
        """Judge *report* and emit the result; *report* itself is left as it is.

        Args:
            report: A report holding ``results``. A verdict it already carries is
                dropped, never mixed with the new one.
            playbooks: The loaded playbooks by path, in the order they judge; the
                built-in playbook judges when there is none.
            formats: Output formats to emit (e.g. ``["json"]``).
            list_rules: When ``True``, progress messages list each rule's result.
            on_progress: Callback receiving the progress messages.

        Raises:
            PlaybookError: When the judged report does not match the report
                schema. Nothing is emitted then.
        """
        judged = run_playbooks(
            tuple(playbooks),
            report,
            show_rules=list_rules,
            on_progress=on_progress,
            preloaded=playbooks,
        )
        validate_report(judged)
        self._sink.emit(Report(judged), formats=list(formats))
        self._presentation.render(Report(judged))
        return JudgedReport(judged)
