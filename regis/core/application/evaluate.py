"""Evaluate — application use-case for the dry-run ``regis evaluate`` path.

Re-runs playbook evaluation against an *existing* analysis report (no analyzer
loop, no envelope assembly, no breach/verdict), validates the result, and emits
it through the :class:`~regis.core.ports.report_sink.ReportSink` port.

Layering: this module imports ``regis.core.*`` only and never imports ``click``.
The CLI adapter loads the input file and translates ``PlaybookError`` into
``click.ClickException`` at the process boundary.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from regis.core.application.playbook_runner import (
    promote_first_playbook,
    run_playbooks,
    validate_report,
)
from regis.core.model.report import Report
from regis.core.ports.presentation_renderer import PresentationRenderer
from regis.core.ports.report_sink import ReportSink


class Evaluate:
    """Evaluate playbooks against an existing report and emit the result."""

    def __init__(self, *, sink: ReportSink, presentation: PresentationRenderer) -> None:
        self._sink = sink
        self._presentation = presentation

    def run(
        self,
        report: dict[str, Any],
        *,
        formats: list[str],
        playbook_paths: tuple[str, ...] = (),
        show_rules: bool = False,
        replay: bool = True,
        on_playbook_progress: Callable[[str], None] | None = None,
        playbooks: Mapping[str, dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Run playbooks against ``report``, validate, emit; return the final report.

        Args:
            report: An existing analysis report (must already contain ``results``).
            formats: Output formats to emit (e.g. ``["json"]``).
            playbook_paths: Paths to playbook files/dirs; uses the built-in default
                when empty.
            show_rules: When ``True``, progress messages include per-rule icons and
                the first playbook's verdict is copied to the top level.
            replay: When ``False``, emit ``report`` as is, without evaluating or
                validating it again (a cached report with no playbook asked).
            on_playbook_progress: Optional callback invoked with progress messages
                during playbook evaluation.
            playbooks: Playbooks already loaded, by path; they are not loaded again.

        Returns:
            The final report dict (with ``playbooks`` populated).

        Raises:
            PlaybookError: When report schema validation fails.
        """
        final_report = report
        if replay:
            final_report = run_playbooks(
                playbook_paths,
                report,
                show_rules=show_rules,
                on_progress=on_playbook_progress,
                **({"preloaded": playbooks} if playbooks else {}),
            )
            if show_rules:
                promote_first_playbook(final_report)
            validate_report(final_report)
        self._sink.emit(Report(final_report), formats=formats)
        self._presentation.render(Report(final_report))
        return final_report
