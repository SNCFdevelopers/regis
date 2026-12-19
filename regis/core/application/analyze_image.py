"""AnalyzeImage — application use-case running the analyzer loop.

Owns *only* the analyzer loop: it builds a ThreadPoolExecutor, dispatches each
analyzer via the hexagonal ``analyze(ctx)`` contract, validates each report,
captures errors into stubs, and reports progress.

Layering: this module imports ``regis.core.*`` only. The ``RegistryClient``
and the regctl ``ImageInspector`` are supplied as **injected callables** by the
CLI composition root, so the core references no adapter type.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from regis.core.application.playbook_runner import (
    promote_first_playbook,
    run_playbooks,
    validate_report,
)
from regis.core.domain.analyzers.document import DocumentAnalyzer
from regis.core.domain.analyzers.metadata import MetadataAnalyzer
from regis.core.domain.context import AnalysisContext
from regis.core.domain.errors import AnalyzerError, RegistryError, ToolError
from regis.core.domain.producers import inputs_digest
from regis.core.domain.rules.breach import breached_slugs
from regis.core.domain.upstream import UpstreamLookup
from regis.core.domain.vex import VexDocument
from regis.core.model.image_reference import ImageReference
from regis.core.model.report import REPORT_SCHEMA_VERSION, Report
from regis.core.ports.document_fetcher import DocumentFetcher
from regis.core.ports.image_inspector import ImageInspector
from regis.core.ports.presentation_renderer import PresentationRenderer
from regis.core.ports.report_sink import ReportSink
from regis.core.ports.tool_runner import ToolRunner

logger = logging.getLogger(__name__)

#: Factory producing a per-image ImageInspector (regctl-backed in production).
InspectorFactory = Callable[[ImageReference], ImageInspector]

#: Decorator that wraps the run-scoped ToolRunner (e.g. CachingToolRunner).
#: Supplied by the composition root; takes (base_tools, share) -> ToolRunner.
ToolsDecorator = Callable[[ToolRunner, bool], ToolRunner]

#: Analyzer names whose tools (grype, syft) read the image; sharing the one
#: local OCI pull is only worth it when BOTH run.
_CVE_ANALYZER = "cve"
_SBOM_ANALYZER = "sbom"


@dataclass(frozen=True)
class AnalyzerOutcome:
    """One analyzer's result, reported to the ``on_progress`` callback.

    ``error_type`` is ``None`` on success; otherwise one of
    ``"registry" | "analysis" | "tool" | "unexpected"``.
    """

    name: str
    elapsed: float
    error_type: str | None = None
    error_message: str | None = None


ProgressCallback = Callable[[AnalyzerOutcome], None]


@dataclass(frozen=True)
class AnalysisResult:
    """Outcome of a full analyze-and-evaluate run."""

    report: dict[str, Any]
    has_breaches: bool
    breach_count: int
    breached_slugs: list[str]


# Maps a caught exception to (error stub "type", AnalyzerOutcome error_type).
_ERROR_KIND: tuple[tuple[type[BaseException], str], ...] = (
    (RegistryError, "registry"),
    (AnalyzerError, "analysis"),
    (ToolError, "tool"),
)


def _classify(exc: BaseException) -> str:
    for exc_type, kind in _ERROR_KIND:
        if isinstance(exc, exc_type):
            return kind
    return "unexpected"


#: Values an analyzer may declare as ``depends_on`` (see report.schema.json).
_DEPENDS_ON = ("image", "database", "time", "call")
#: What a ``producers`` entry keeps of the database an analyzer reports.
_DATABASE_KEYS = ("built_at", "version", "checksum")


class AnalyzeImage:
    """Run the selected analyzers against an image and collect their reports."""

    def __init__(
        self,
        *,
        tools: ToolRunner,
        inspector_factory: InspectorFactory,
        sink: ReportSink,
        presentation: PresentationRenderer,
        tools_decorator: ToolsDecorator | None = None,
        document_fetcher: DocumentFetcher | None = None,
        upstream_inspector_factory: InspectorFactory | None = None,
        vex_documents: tuple[VexDocument, ...] = (),
    ) -> None:
        self._document_fetcher = document_fetcher
        self._vex_documents = vex_documents
        # The upstream lives on another registry: it never receives the
        # credentials of the analyzed one. Without a factory, tags are read on the image.
        self._upstream_inspector_factory = upstream_inspector_factory
        self._tools = tools
        self._inspector_factory = inspector_factory
        self._sink = sink
        self._presentation = presentation
        self._tools_decorator = tools_decorator

    # ------------------------------------------------------------------
    # Dispatch
    # ------------------------------------------------------------------

    def _dispatch(
        self,
        analyzer: Any,
        image: ImageReference,
        inspector: ImageInspector,
        tools: ToolRunner,
        metadata: Mapping[str, Any] | None = None,
        upstream: UpstreamLookup | None = None,
    ) -> dict[str, Any]:
        """Run one analyzer instance against a shared inspector + tools; validate."""
        ctx = AnalysisContext(
            image, inspector, tools, metadata or {}, upstream, self._vex_documents
        )
        report = analyzer.analyze(ctx)
        analyzer.validate(report)
        return report

    def _upstream_lookup(
        self,
        image: ImageReference,
        inspector: ImageInspector,
        tools: ToolRunner,
        metadata: Mapping[str, Any] | None,
    ) -> UpstreamLookup:
        """Return the run's upstream lookup; it resolves nothing until asked."""
        return UpstreamLookup(
            image, inspector, tools, metadata or {}, self._upstream_inspector_factory
        )

    def producer_of(
        self,
        analyzer_cls: type,
        report: dict[str, Any],
        metadata: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Say what produced *report*: what it depends on, the tool, its version, its inputs.

        Read from what the analyzer class declares, so no analyzer writes it and
        none can forget it. A class that declares nothing depends on ``time``.
        *metadata* is the run's ``--meta``; an analyzer that reads inputs gets the
        digest of those it used.
        """
        # A plugin may declare anything: an unknown value falls back to ``time``,
        # which allows no reuse, so the report always validates.
        declared = getattr(analyzer_cls, "depends_on", None)
        entry: dict[str, Any] = {
            "depends_on": declared if declared in _DEPENDS_ON else "time"
        }
        tool = getattr(analyzer_cls, "tool", "")
        # An analyzer may skip its tool; the entry names it only when it was called.
        if isinstance(tool, str) and tool and self._tools.tool_invoked(tool):
            entry["tool"] = tool
            version = self._tools.tool_version(tool)
            if isinstance(version, str) and version:
                entry["tool_version"] = version
        database = self._database_of(analyzer_cls, report)
        if database:
            entry["database"] = database
        digest = self._inputs_digest(analyzer_cls, report, metadata or {})
        if digest:
            entry["inputs_digest"] = digest
        return entry

    @staticmethod
    def _inputs_digest(
        analyzer_cls: type, report: dict[str, Any], metadata: Mapping[str, Any]
    ) -> str | None:
        """Return the digest of the inputs an analyzer used, ``None`` when it reads none."""
        name = getattr(analyzer_cls, "name", "")
        analyzers = metadata.get("analyzers")
        declared = analyzers.get(name) if isinstance(analyzers, Mapping) else None
        inputs_of = getattr(analyzer_cls, "inputs_of", None)
        try:
            inputs = (
                inputs_of(report, declared if isinstance(declared, Mapping) else {})
                if callable(inputs_of)
                else None
            )
            if not isinstance(inputs, Mapping):
                return None
            return inputs_digest(inputs)
        # Recording an origin must never fail a run that succeeded.
        except Exception:  # noqa: BLE001
            return None

    @staticmethod
    def _database_of(analyzer_cls: type, report: dict[str, Any]) -> dict[str, str]:
        """Return the database an analyzer reports, reduced to the recorded keys."""
        database_of = getattr(analyzer_cls, "database_of", None)
        try:
            database = database_of(report) if callable(database_of) else None
        # Recording an origin must never fail a run that succeeded.
        except Exception:  # noqa: BLE001
            return {}
        if not isinstance(database, dict):
            return {}
        return {key: str(database[key]) for key in _DATABASE_KEYS if database.get(key)}

    def run_one(
        self,
        image: ImageReference,
        analyzer_cls: type,
        metadata: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run a single analyzer class and return its report (re-raises on error).

        The ``tools_decorator`` is intentionally NOT applied here: a single
        analyzer has nothing to share a layout with, so it scans the remote ref
        directly via ``self._tools``.
        """
        analyzer = analyzer_cls()
        inspector = self._inspector_factory(image)
        start = time.monotonic()
        try:
            upstream = self._upstream_lookup(image, inspector, self._tools, metadata)
            return self._dispatch(
                analyzer, image, inspector, self._tools, metadata, upstream
            )
        finally:
            logger.debug(
                "analyzer %s finished in %.2fs",
                getattr(analyzer, "name", analyzer_cls.__name__),
                time.monotonic() - start,
            )

    # ------------------------------------------------------------------
    # Parallel loop
    # ------------------------------------------------------------------

    def run(
        self,
        image: ImageReference,
        selected: Mapping[str, type],
        *,
        max_workers: int = 4,
        on_progress: ProgressCallback | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Run ``selected`` analyzers in parallel; return {name: report-or-stub}.

        Failures are captured as ``{"analyzer": name, "error": {...}}`` stubs so a
        single analyzer cannot abort the run. ``on_progress`` (if given) is called
        once per analyzer **from the draining thread** (not the workers), so a
        click-based callback prints without interleaving.
        """
        reports: dict[str, Any] = {}
        if not selected:
            return reports
        start_times: dict[str, float] = {}
        inspector = self._inspector_factory(image)
        share = _CVE_ANALYZER in selected and _SBOM_ANALYZER in selected
        tools = (
            self._tools_decorator(self._tools, share)
            if self._tools_decorator is not None
            else self._tools
        )

        upstream = self._upstream_lookup(image, inspector, tools, metadata)

        def _timed(name: str, cls: type) -> tuple[str, dict[str, Any]]:
            # Record the start time before instantiation so a constructor that
            # raises is still timed and the draining thread reads a real elapsed.
            start_times[name] = time.monotonic()
            try:
                return name, self._dispatch(
                    cls(), image, inspector, tools, metadata, upstream
                )
            finally:
                logger.debug(
                    "analyzer %s finished in %.2fs",
                    name,
                    time.monotonic() - start_times[name],
                )

        workers = min(max_workers, len(selected)) or 1
        try:
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = {
                    executor.submit(_timed, name, cls): name
                    for name, cls in selected.items()
                }
                for future in as_completed(futures):
                    name = futures[future]
                    elapsed = time.monotonic() - start_times.get(name, time.monotonic())
                    try:
                        _, report = future.result()
                        reports[name] = report
                        if on_progress is not None:
                            on_progress(AnalyzerOutcome(name, elapsed))
                    # Capture and classify any analyzer failure; never abort the run.
                    except Exception as exc:  # noqa: BLE001
                        kind = _classify(exc)
                        reports[name] = {
                            "analyzer": name,
                            "error": {"type": kind, "message": str(exc)},
                        }
                        if on_progress is not None:
                            on_progress(AnalyzerOutcome(name, elapsed, kind, str(exc)))
        finally:
            # The ThreadPoolExecutor 'with' block joins before this runs, so no
            # worker is still reading a layout when it is removed. Duck-typed on
            # purpose: only a run-scoped decorator (CachingToolRunner) is
            # closeable, and we keep `close` off the ToolRunner port rather than
            # add a Closeable protocol for this single call site.
            close = getattr(tools, "close", None)
            if callable(close):
                close()
        return reports

    # ------------------------------------------------------------------
    # Full pipeline: analyze + playbooks + emit
    # ------------------------------------------------------------------

    def run_and_evaluate(
        self,
        image: ImageReference,
        selected: Mapping[str, type],
        *,
        url: str,
        digest: str,
        formats: list[str],
        metadata: dict[str, Any] | None = None,
        meta_schema_paths: Sequence[Path] = (),
        meta_advisory: bool = False,
        playbook_paths: tuple[str, ...] = (),
        show_rules: bool = False,
        on_playbook_progress: Callable[[str], None] | None = None,
        fail_level: str = "critical",
        max_workers: int = 4,
        on_progress: ProgressCallback | None = None,
        sources: dict[str, dict[str, Any]] | None = None,
        playbooks: Mapping[str, dict[str, Any]] | None = None,
    ) -> AnalysisResult:
        """Run analyzers, assemble the envelope, evaluate playbooks, validate, emit.

        Args:
            image: The image reference to analyze.
            selected: Mapping of analyzer name to class.
            url: The image URL string (for the request envelope).
            digest: The resolved image digest.
            formats: Output formats to emit (e.g. ``["json"]``).
            metadata: Optional arbitrary metadata to embed in the report envelope.
            meta_schema_paths: Schemas extending the well-known metadata schema, in
                resolution order. Resolved by the caller (bundle schemas first, then
                explicit ``--meta-schema`` paths).
            meta_advisory: Record the metadata check as a derogation. Validation and
                the report are unchanged; only the caller suspends its own sanction.
            playbook_paths: Paths to playbook files/dirs; uses built-in default when
                empty.
            show_rules: When ``True``, progress messages include per-rule icons.
            on_playbook_progress: Optional callback invoked with progress messages
                during playbook evaluation.
            playbooks: Playbooks already loaded, by path; they are not loaded again.
            fail_level: Severity threshold for breach detection
                (``"critical"`` | ``"warning"`` | ``"info"`` | ``"none"``).
            max_workers: Maximum threads for the analyzer loop.
            on_progress: Optional callback invoked once per analyzer completion.
            sources: The validated ``--source`` declarations. Without them the
                ``document`` analyzer is left out of the run.

        Returns:
            An :class:`AnalysisResult` with the final report and breach summary.

        Raises:
            AnalyzerError: When ``selected`` is empty (no analyzers to run), or when a
                declared metadata schema cannot be read.
            PlaybookError: When report schema validation fails.
        """
        from importlib.metadata import version as _pkg_version

        # The metadata analyzer is a pure function of user input — it needs no image,
        # inspector or tools, and its constructor arguments cannot travel through the
        # generic `cls()` loop. Run it outside the pool so it sees the real --meta
        # values and so an unreadable schema aborts instead of becoming an error stub.
        run_metadata = MetadataAnalyzer.name in selected
        # The document analyzer needs the --source declarations and the metadata
        # that fills their URLs; it runs outside the pool too, and only when asked.
        run_document = DocumentAnalyzer.name in selected and bool(sources)
        loop_selected = {
            name: cls
            for name, cls in selected.items()
            if name not in (MetadataAnalyzer.name, DocumentAnalyzer.name)
        }

        reports = (
            self.run(
                image,
                loop_selected,
                max_workers=max_workers,
                on_progress=on_progress,
                metadata=metadata,
            )
            if loop_selected
            else {}
        )
        if run_metadata:
            started = time.monotonic()
            reports[MetadataAnalyzer.name] = MetadataAnalyzer(
                metadata=metadata,
                meta_schema_paths=meta_schema_paths,
                advisory=meta_advisory,
            ).analyze()
            if on_progress is not None:
                on_progress(
                    AnalyzerOutcome(MetadataAnalyzer.name, time.monotonic() - started)
                )
        if run_document:
            started = time.monotonic()
            try:
                analyzer = DocumentAnalyzer(sources, metadata, self._document_fetcher)
                report = analyzer.analyze()
                analyzer.validate(report)
                reports[DocumentAnalyzer.name] = report
                outcome = AnalyzerOutcome(
                    DocumentAnalyzer.name, time.monotonic() - started
                )
            # Same contract as the pool: a failure is a stub, never a pass.
            except Exception as exc:  # noqa: BLE001
                kind = _classify(exc)
                reports[DocumentAnalyzer.name] = {
                    "analyzer": DocumentAnalyzer.name,
                    "error": {"type": kind, "message": str(exc)},
                }
                outcome = AnalyzerOutcome(
                    DocumentAnalyzer.name, time.monotonic() - started, kind, str(exc)
                )
            if on_progress is not None:
                on_progress(outcome)
        if not reports:
            raise AnalyzerError("All analyzers failed.")

        envelope: dict[str, Any] = {
            "schemaVersion": REPORT_SCHEMA_VERSION,
            "version": _pkg_version("regis"),
            "request": {
                "url": url,
                "registry": image.registry,
                "repository": image.repository,
                "tag": image.tag,
                "digest": digest,
                "analyzers": sorted(reports.keys()),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            "results": reports,
            "producers": {
                name: self.producer_of(selected[name], reports[name], metadata)
                for name in sorted(reports)
                if name in selected
            },
        }
        if metadata:
            envelope["metadata"] = metadata

        final_report = run_playbooks(
            playbook_paths,
            envelope,
            show_rules=show_rules,
            on_progress=on_playbook_progress,
            **({"preloaded": playbooks} if playbooks else {}),
        )
        if show_rules:
            promote_first_playbook(final_report)

        validate_report(final_report)
        self._sink.emit(Report(final_report), formats=formats)
        self._presentation.render(Report(final_report))

        breached = breached_slugs(final_report.get("rules", []), fail_level)
        return AnalysisResult(final_report, bool(breached), len(breached), breached)
