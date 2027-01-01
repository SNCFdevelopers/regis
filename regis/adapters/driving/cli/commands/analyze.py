"""analyze, evaluate, and list commands."""

from __future__ import annotations

import functools
import json
import logging
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import click

from regis.adapters.driven.analyzers.entry_point_provider import (
    EntryPointAnalyzerProvider,
)
from regis.adapters.driven.registry.client import RegistryClient
from regis.adapters.driven.registry.parser import parse_image_url
from regis.adapters.driven.telemetry import exporting
from regis.adapters.driving.cli.composition import (
    build_analyze_image,
    build_judge_report,
)
from regis.core.application.analyze_image import AnalyzerOutcome
from regis.core.application.judge_report import JudgedReport
from regis.core.application.playbook_runner import (
    load_playbooks as _load_playbooks,
    unjudged,
)
from regis.core.domain import telemetry
from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.errors import (
    AnalyzerError,
    PlaybookError,
    UntrustedPlaybookError,
)
from regis.core.domain.vex import VexDocument
from regis.core.domain.producers import aged_warnings, parse_duration
from regis.core.domain.results import (
    inputs_differ,
    with_metadata,
    with_result,
    without_result,
)
from regis.core.model.image_reference import ImageReference
from regis.utils.report import (
    _echo_progress,
    ensure_schema_version,
    format_output_path,
    set_nested_value,
    validate_report,
)

logger = logging.getLogger(__name__)

# Analyzer discovery goes through the AnalyzerProvider port. The module-level
# instance + the `_discover_analyzers` binding are kept as the test patch seam
# (`regis.adapters.driving.cli.commands.analyze._discover_analyzers`).
_analyzer_provider = EntryPointAnalyzerProvider()
_discover_analyzers = _analyzer_provider.available

#: Maps an AnalyzerOutcome.error_type to its human-readable CLI label.
_ERROR_LABEL: dict[str, str] = {
    "registry": "registry error",
    "analysis": "analysis error",
    "tool": "tool error",
    "unexpected": "unexpected error",
}


def _traced(command: Callable[..., None]) -> Callable[..., None]:
    """Record a command as the analysis of an image, and export it when asked to."""

    @functools.wraps(command)
    def run(*args: Any, **kwargs: Any) -> None:
        with exporting(), telemetry.analysis(os.environ):
            command(*args, **kwargs)

    return run


def _info(msg: str, *, quiet: bool, err: bool = True) -> None:
    """Print informational output to stderr unless quiet mode is active."""
    if not quiet:
        click.echo(msg, err=err)


def _render_verdict_block(final_report: dict[str, Any], *, quiet: bool) -> None:
    """Print the evaluation verdict (tier · score · conclusion, badges, failed rules) to stderr.

    Multi-line block, click-coloured. Suppressed under --quiet. Prints nothing
    when no playbook was evaluated.
    """
    if quiet:
        return

    from regis.core.domain.playbook.verdict import (
        LEVEL_STYLE,
        badge_emoji,
        build_verdict,
        format_counts,
        headline,
        level_emoji,
    )

    v = build_verdict(final_report)
    if not v.evaluated:
        return

    # Headline: "🥈 Silver · 78/100 · accepted"
    title = headline(v.tier, v.tier_icon, v.score, v.conclusion)
    click.echo(f"  {click.style(title, bold=True)}", err=True)

    # Counts line (shared across surfaces)
    click.echo(f"  {format_counts(v)}", err=True)

    # Badges line
    if v.badges:
        chips = "   ".join(f"{badge_emoji(b.klass)} {b.label}" for b in v.badges)
        click.echo(f"  {chips}", err=True)

    # Failed and incomplete rules — pad the severity and [slug] columns so the
    # messages all line up. Each line reads: "<glyph> <emoji> <level>  [slug]  <msg>".
    rules = (*v.failures, *v.incompletes, *v.errors)
    tag_width = max((len(r.slug) + 2 for r in rules), default=0)
    level_width = max((len(r.level) for r in rules), default=0)
    for f in v.failures:
        colour = LEVEL_STYLE.get(f.level, None)
        severity = f"{level_emoji(f.level) or '⬜'} {f.level:<{level_width}}"
        line = f"  ✗ {severity}  {f'[{f.slug}]':<{tag_width}}   {f.message}"
        click.echo(click.style(line, fg=colour) if colour else line, err=True)
    for i in v.incompletes:
        severity = f"{level_emoji(i.level) or '⬜'} {i.level:<{level_width}}"
        click.echo(
            f"  ⚠ {severity}  {f'[{i.slug}]':<{tag_width}}   {i.message}", err=True
        )
    for e in v.errors:
        severity = f"{level_emoji(e.level) or '⬜'} {e.level:<{level_width}}"
        line = f"  ‼ {severity}  {f'[{e.slug}]':<{tag_width}}   {e.message}"
        click.echo(click.style(line, fg="magenta"), err=True)


def _deep_merge(base: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
    """Return *base* updated with *update*, nested mappings merged key by key.

    ``--merge-meta analyzers.endoflife.version=3`` keeps an existing
    ``analyzers.endoflife.product``; a non-mapping value replaces what it meets.
    """
    merged = dict(base)
    for key, value in update.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _parse_meta(meta: tuple[str, ...]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for item in meta:
        if "=" in item:
            k, v = item.split("=", 1)
            set_nested_value(result, k, v)
        else:
            set_nested_value(result, item, "true")
    return result


#: Exit code for a malformed call: the supplied --meta does not satisfy a schema in
#: force. Distinct from 1 (the image was refused by the rules, or regis could not run)
#: and from Click's 2 (usage error), so an orchestrator can tell "bad invocation" from
#: "bad image" without reading the report.
#
# incongru-voix: lessig — a bundle's meta.schema.json now fails its consumers' pipelines,
# regulated by architecture (sys.exit, checked before any other outcome) — recours: none
# in the tool; the schema's author and the caller who pays for it may be different people.
# Full four-modality analysis and the open question in
# openspec/changes/metadata-validation-enforcement/design.md § Regulation analysis.
EXIT_METADATA_INVALID = 3

#: Exit code for a playbook pulled from a registry that no trusted playbook signer
#: signed: the rule that would judge the image cannot be trusted, so nothing is judged.
EXIT_PLAYBOOK_UNTRUSTED = 4

_ALLOW_UNSIGNED_HELP = (
    "Load an oci:// playbook that no trusted playbook signer signed. For "
    "development only: the report says it was used."
)


def _prepare_playbooks(
    playbook_paths: tuple[str, ...],
    *,
    allow_unsigned: bool,
    quiet: bool,
) -> tuple[tuple[str, ...], dict[str, dict[str, Any]]]:
    """Pull the oci:// playbooks, then load every playbook once.

    Return the local paths the playbooks were loaded from, in the given order (an
    oci:// reference becomes its cached bundle directory), and the loaded
    playbooks by local path. A playbook pulled from a registry carries its
    ``source``. Exit 4 when a registry playbook is not signed by a trusted signer.
    """
    from regis.adapters.driven.playbook.oci import is_oci
    from regis.adapters.driving.cli.composition import build_playbook_store

    local: list[str] = []
    sources: dict[str, dict[str, Any]] = {}
    store = None
    for path in playbook_paths:
        if not is_oci(path):
            local.append(path)
            continue
        store = store or build_playbook_store()
        _info(f"  Pulling playbook: {path}...", quiet=quiet)
        try:
            fetched = store.fetch(path, allow_unsigned=allow_unsigned)
        except UntrustedPlaybookError as exc:
            click.echo(f"Error: {exc}", err=True)
            telemetry.report_error(exc)  # nothing is judged
            sys.exit(EXIT_PLAYBOOK_UNTRUSTED)
        except PlaybookError as exc:
            raise click.ClickException(str(exc)) from exc
        signer = fetched.source["signer"]
        if signer is None:
            _info(
                f"  Warning: {path} ({fetched.source['digest']}) is not signed by a "
                f"trusted playbook signer; loaded because of --allow-unsigned-playbook.",
                quiet=quiet,
            )
        else:
            who = signer.get("key") or signer.get("identity")
            _info(f"    {fetched.source['digest']}, signed by {who}", quiet=quiet)
        local.append(str(fetched.path))
        sources[str(fetched.path)] = fetched.source
    paths = tuple(local)
    try:
        return paths, _load_playbooks(paths, sources)
    except PlaybookError as exc:
        raise click.ClickException(str(exc)) from exc


def _resolve_meta_schemas(
    playbook_paths: tuple[str, ...],
    explicit: tuple[Path, ...],
    *,
    has_meta: bool,
    quiet: bool,
) -> list[Path]:
    """Collect the metadata schemas in force, bundle schemas first.

    Warns when metadata was supplied but no schema can be loaded — a playbook passed
    as a file cannot carry a ``meta.schema.json``, which would otherwise
    disable a declared requirement without a word.
    """
    from regis.core.domain.playbook.loader import bundle_meta_schema_path, is_bundle

    resolved: list[Path] = []
    unusable: list[str] = []
    for path in playbook_paths:
        if not is_bundle(path):
            unusable.append(str(path))
            continue
        schema = bundle_meta_schema_path(path)
        if schema is not None:
            resolved.append(schema)
    resolved.extend(explicit)

    if has_meta and not resolved and unusable:
        _info(
            f"  Warning: --meta supplied but no metadata schema is in force — "
            f"{', '.join(unusable)} is not a bundle directory, so it cannot carry a "
            f"meta.schema.json. Required fields are not enforced.",
            quiet=quiet,
        )
    return resolved


def _read_by_playbooks(
    all_analyzers: Mapping[str, type[BaseAnalyzer]],
    playbooks: Mapping[str, dict[str, Any]],
    *,
    quiet: bool,
) -> dict[str, type[BaseAnalyzer]]:
    """Keep the analyzers that the loaded playbooks read, and say which are left out.

    ``metadata`` always stays: it validates ``--meta``, and a malformed call must
    exit 3 whatever the playbook reads.
    """
    from regis.core.domain.analyzers.metadata import MetadataAnalyzer
    from regis.core.domain.playbook.selection import analyzers_read_by

    criteria = {name: cls.default_criteria() for name, cls in all_analyzers.items()}
    read = analyzers_read_by(playbooks.values(), criteria)
    read.add(MetadataAnalyzer.name)

    left_out = sorted(set(all_analyzers) - read)
    if left_out:
        _info(
            f"  Leaving out {len(left_out)} analyzer(s) that no playbook reads: "
            f"{', '.join(left_out)}. List one in the playbook's spec.analyzers, "
            f"or pass --analyzer, to run it.",
            quiet=quiet,
        )
    return {name: cls for name, cls in all_analyzers.items() if name in read}


def _read_by_default_playbook(
    analyzers: Mapping[str, type[BaseAnalyzer]],
) -> dict[str, type[BaseAnalyzer]]:
    """Keep the analyzers the built-in playbook reads, for a run that names none."""
    from regis.core.application.playbook_runner import default_playbook_paths
    from regis.core.domain.playbook.selection import analyzers_read_by

    try:
        default = _load_playbooks(default_playbook_paths())
    except PlaybookError as exc:
        raise click.ClickException(str(exc)) from exc
    criteria = {name: cls.default_criteria() for name, cls in analyzers.items()}
    read = analyzers_read_by(default.values(), criteria)
    return {name: cls for name, cls in analyzers.items() if name in read}


def _select_analyzers(
    analyzer_names: tuple[str, ...],
    skip_analyzers: tuple[str, ...],
    playbooks: Mapping[str, dict[str, Any]],
    *,
    quiet: bool,
) -> dict[str, type[BaseAnalyzer]]:
    """Return the analyzers to run: named ones, else those the playbooks read, else all."""
    all_analyzers = _discover_analyzers()
    if not all_analyzers:
        raise click.ClickException("No analyzers found. Is regis installed correctly?")

    if analyzer_names:
        selected: dict[str, type[BaseAnalyzer]] = {}
        for name in analyzer_names:
            if name not in all_analyzers:
                available = ", ".join(sorted(all_analyzers))
                raise click.ClickException(
                    f"Unknown analyzer '{name}'. Available: {available}"
                )
            selected[name] = all_analyzers[name]
    elif playbooks:
        selected = _read_by_playbooks(all_analyzers, playbooks, quiet=quiet)
        if not selected:
            raise click.ClickException(
                "The playbooks read no installed analyzer — nothing to run. "
                "Name one in a rule or in spec.analyzers, or pass --analyzer."
            )
    else:
        selected = dict(all_analyzers)

    for skip_name in skip_analyzers:
        if skip_name not in all_analyzers:
            click.echo(
                f"  Warning: --skip references unknown analyzer '{skip_name}'",
                err=True,
            )
            continue
        selected.pop(skip_name, None)

    if not selected:
        raise click.ClickException("All analyzers were skipped — nothing to run.")
    return selected


def _invalid_report(report: dict[str, Any]) -> str | None:
    """Why *report* fails the report schema, or ``None`` when it passes."""
    from regis.core.application.playbook_runner import validate_report as core_validate
    from regis.core.domain.errors import PlaybookError

    try:
        core_validate(report)
    except PlaybookError as exc:
        return str(exc)
    return None


def _missing_from_cache(
    report: dict[str, Any], selected: Mapping[str, type[BaseAnalyzer]]
) -> list[str]:
    """Name the selected analyzers a cached report holds no result for.

    ``metadata`` and ``document`` are left aside: they read the call, not the
    image, and ``document`` only runs when sources are given.
    """
    from regis.core.domain.analyzers.document import DocumentAnalyzer
    from regis.core.domain.analyzers.metadata import MetadataAnalyzer

    held = set(report.get("results") or {})
    aside = {MetadataAnalyzer.name, DocumentAnalyzer.name}
    return sorted(set(selected) - held - aside)


def _judge(
    report: Mapping[str, Any],
    playbooks: Mapping[str, dict[str, Any]],
    *,
    formats: list[str],
    **sink_options: Any,
) -> JudgedReport:
    """Judge a report and emit it: the one step every path to a verdict ends with.

    ``sink_options`` go to :func:`build_judge_report` (where and how to write).
    """
    try:
        judged = build_judge_report(**sink_options).run(
            report,
            playbooks,
            formats=formats,
            on_progress=_echo_progress,
        )
    except PlaybookError as exc:
        raise click.ClickException(str(exc)) from exc
    telemetry.set_outcome(judged.report)
    return judged


def _conclude(
    judged: JudgedReport, *, fail: bool, fail_level: str, quiet: bool
) -> None:
    """Show the verdict, then exit with the code it calls for.

    A malformed call outranks the verdict: exit 3 comes before any breach check, so
    the caller is told the invocation was wrong rather than that the image was refused.
    """
    _render_verdict_block(judged.report, quiet=quiet)
    _exit_if_metadata_invalid(judged.report, quiet=quiet)
    breaches = judged.breaches(fail_level) if fail else []
    if breaches:
        click.echo(
            f"\nError: Analysis failed due to {len(breaches)} rule breaches "
            f"at level '{fail_level}' or above:",
            err=True,
        )
        # The verdict block shows the first playbook; any of them can fail the call.
        for breach in breaches:
            click.echo(f"  - {breach.slug} ({breach.playbook})", err=True)
        sys.exit(1)


def _metadata_result(
    metadata: dict[str, Any], schemas: Sequence[Path], *, advisory: bool
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate the metadata of a call; return the result and its producer."""
    from regis.core.domain.analyzers.metadata import MetadataAnalyzer

    try:
        result = MetadataAnalyzer(
            metadata=metadata, meta_schema_paths=schemas, advisory=advisory
        ).analyze()
    except AnalyzerError as exc:
        raise click.ClickException(str(exc)) from exc
    # Metadata runs no tool: its entry is only what it declares.
    return result, {"depends_on": MetadataAnalyzer.depends_on}


def _read_cache(
    path: Path,
    to_cover: Mapping[str, type[BaseAnalyzer]],
    *,
    metadata: dict[str, Any],
    has_vex: bool,
    has_sources: bool,
    quiet: bool,
) -> dict[str, Any] | None:
    """Return the cached report when its results answer this call, else say why not.

    Only the analyzer results are worth reusing. The metadata it carries is the
    one of an earlier call, and its verdict the one of an earlier judgment.
    """
    if not path.exists():
        return None
    try:
        cached = unjudged(json.loads(path.read_text(encoding="utf-8")))
        ensure_schema_version(cached)
        invalid = _invalid_report(cached)
    except Exception as exc:  # noqa: BLE001 - an unreadable cache is a miss
        logger.debug("Cache lookup failed: %s", exc)
        return None
    if invalid:
        reason = f"does not match the report schema ({invalid})"
    elif missing := _missing_from_cache(cached, to_cover):
        reason = f"lacks {', '.join(missing)}"
    elif differs := inputs_differ(
        cached, metadata=metadata, has_vex=has_vex, has_sources=has_sources
    ):
        reason = f"is not reused: {differs}"
    else:
        _info(f"  Using cached report from {path}", quiet=quiet)
        return cached
    _info(f"  Cached report at {path} {reason}: analyzing again.", quiet=quiet)
    return None


def _load_vex(paths: tuple[Path, ...]) -> tuple[VexDocument, ...]:
    """Read the ``--vex`` files; one that is not an OpenVEX document stops the run."""
    from regis.core.domain.vex import VexError, check_document

    documents = []
    for path in paths:
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
            check_document(body)
        except (ValueError, VexError) as exc:
            raise click.ClickException(
                f"{path}: not an OpenVEX document: {exc}"
            ) from exc
        documents.append(VexDocument("file", str(path), body))
    return tuple(documents)


def _load_sources(paths: tuple[Path, ...]) -> dict[str, dict[str, Any]]:
    """Read and validate the ``--source`` files; a name declared twice is refused."""
    import yaml

    from regis.core.domain.analyzers.document import validate_sources

    sources: dict[str, dict[str, Any]] = {}
    for path in paths:
        try:
            declared = validate_sources(
                yaml.safe_load(path.read_text(encoding="utf-8"))
            )
        except (AnalyzerError, yaml.YAMLError) as exc:
            raise click.ClickException(f"{path}: {exc}") from exc
        for name in declared.keys() & sources.keys():
            raise click.ClickException(f"{path}: source '{name}' is declared twice")
        sources.update(declared)
    return sources


def _exit_if_metadata_invalid(report: dict[str, Any], *, quiet: bool) -> None:
    """Exit 3 when metadata violates a schema in force, unless the run is advisory.

    The advisory mode is read from the report (``results.metadata.enforcement``) rather
    than from the flag, so the normal and ``--rerun`` paths share one rule and the
    written artefact is the single source of truth for what was enforced.

    Two cases leave the exit code untouched but still report the violation, because a
    suspended sanction must stay legible: no schema source beyond the well-known one
    (a caller who opted into nothing), and an explicit advisory run.
    """
    result = report.get("results", {}).get("metadata")
    if not isinstance(result, dict) or result.get("valid", True):
        return

    invalid = {
        field: entry.get("error", "invalid")
        for field, entry in result.get("metadata_validation", {}).items()
        if isinstance(entry, dict) and not entry.get("valid", True)
    }
    detail = "; ".join(f"{field}: {msg}" for field, msg in invalid.items())
    sources = result.get("schema_sources") or []

    if not sources:
        _info(
            f"  Warning: metadata does not satisfy the well-known schema: {detail}",
            quiet=quiet,
        )
        return

    if result.get("enforcement") == "advisory":
        # Never silenced by --quiet: an advisory mode the operator asked for is exactly
        # what a later reader needs to see, and it is recorded in the report too.
        click.echo(
            click.style(
                f"\nWarning: metadata does not satisfy the required schema "
                f"(advisory, not enforced): {detail}",
                fg="yellow",
            ),
            err=True,
        )
        click.echo(f"Checked against: {', '.join(sources)}", err=True)
        return

    click.echo(
        click.style(
            "\nError: metadata does not satisfy the required schema:", fg="red"
        ),
        err=True,
    )
    for field, msg in invalid.items():
        click.echo(click.style(f"  {field}: {msg}", fg="red"), err=True)
    click.echo(f"Checked against: {', '.join(sources)}", err=True)
    sys.exit(EXIT_METADATA_INVALID)


@click.command()
@click.argument("url", required=False, default="")
@click.option(
    "--rerun",
    "rerun",
    default=None,
    help="Re-run a single analyzer against an existing report (requires --report).",
)
@click.option(
    "--report",
    "report_dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Existing report directory to update (requires --rerun).",
)
@click.option(
    "-a",
    "--analyzer",
    "analyzer_names",
    multiple=True,
    help=(
        "Run only the specified analyzer(s). Can be repeated. "
        "Default: the analyzers the --playbook files read, or all without --playbook."
    ),
)
@click.option(
    "--skip",
    "skip_analyzers",
    multiple=True,
    help=(
        "Exclude the specified analyzer(s) from the run. Can be repeated. "
        "Run `regis list` to see available analyzer names."
    ),
)
@click.option(
    "-p",
    "--playbook",
    "playbook_paths",
    multiple=True,
    envvar="REGIS_PLAYBOOK",
    show_envvar=True,
    help=(
        "Playbook to evaluate: a local YAML/JSON file or bundle directory, or a "
        "signed oci://<registry>/<repository>:<tag> (or @sha256:<digest>) artifact. "
        "Can be repeated. Default: built-in playbook."
    ),
)
@click.option(
    "--allow-unsigned-playbook",
    "allow_unsigned_playbook",
    is_flag=True,
    default=False,
    envvar="REGIS_ALLOW_UNSIGNED_PLAYBOOK",
    show_envvar=True,
    help=_ALLOW_UNSIGNED_HELP,
)
@click.option(
    "-o",
    "--output",
    "output_template",
    envvar="REGIS_OUTPUT",
    show_envvar=True,
    help="Output filename template (e.g. 'report.{format}'). If not provided and one format requested, outputs to stdout.",
)
@click.option(
    "-D",
    "--output-dir",
    "output_dir_template",
    envvar="REGIS_OUTPUT_DIR",
    show_envvar=True,
    help="Base directory template for output files (e.g. 'reports/{repository}').",
    default="reports/{registry}/{repository}/{digest}",
)
@click.option(
    "--pretty/--no-pretty",
    default=True,
    help="Pretty-print the JSON output (default: on).",
)
@click.option(
    "-m",
    "--meta",
    "meta",
    multiple=True,
    help="Arbitrary metadata in key=value format. Can be repeated. Supports dot notation (e.g. ci.job_id=123).",
)
@click.option(
    "--meta-schema",
    "meta_schema_paths",
    multiple=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help=(
        "Path to a JSON Schema constraining --meta values. Can be repeated. "
        "Stacks with any playbook bundle meta.schema.json; a violation exits 3."
    ),
)
@click.option(
    "--source",
    "source_paths",
    multiple=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    envvar="REGIS_SOURCES",
    show_envvar=True,
    help=(
        "YAML file declaring external JSON documents for the document analyzer. "
        "Can be repeated. Tokens come from the environment variables it names."
    ),
)
@click.option(
    "--vex",
    "vex_paths",
    multiple=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    envvar="REGIS_VEX",
    show_envvar=True,
    help=(
        "OpenVEX document whose statements set findings of the cve analyzer aside "
        "(not_affected, fixed). Can be repeated. Attested OpenVEX documents are read "
        "too, when a trusted signer verified them."
    ),
)
@click.option(
    "--meta-advisory",
    "meta_advisory",
    is_flag=True,
    default=False,
    envvar="REGIS_META_ADVISORY",
    show_envvar=True,
    help=(
        "Report metadata violations without failing: keeps the findings in the report "
        "and returns 0. Records enforcement='advisory' so a downstream consumer sees "
        "the advisory mode and can refuse it."
    ),
)
@click.option(
    "--html",
    "html_single",
    is_flag=True,
    default=False,
    help="Generate a self-contained single-file HTML report (report.html).",
)
@click.option(
    "--sections",
    "sections",
    default="all",
    help=(
        "Sections to include in the HTML report: 'all' (default), 'summary', "
        "or comma-separated analyzer slugs (e.g. 'cve,hadolint'). "
        "Only applies to --html."
    ),
)
@click.option(
    "--theme",
    default="default",
    type=click.Choice(["default"], case_sensitive=False),
    help="Theme to use for HTML report (default: default).",
)
@click.option(
    "--auth",
    "auth",
    multiple=True,
    help="Credentials in registry.domain=user:pass format. Can be repeated.",
)
@click.option(
    "--platform",
    envvar="REGIS_PLATFORM",
    show_envvar=True,
    help="Target platform for multi-arch images (e.g. linux/amd64).",
)
@click.option(
    "--cache",
    is_flag=True,
    help="Use existing report.json as cache if available.",
)
@click.option(
    "--fail",
    is_flag=True,
    default=False,
    help="Fail command execution if any rule is breached.",
)
@click.option(
    "--fail-level",
    default="critical",
    type=click.Choice(["info", "warning", "critical"], case_sensitive=False),
    help="Minimum rule level that triggers a command failure (default: critical).",
)
@click.option(
    "--max-workers",
    default=4,
    show_default=True,
    type=click.IntRange(1, 20),
    envvar="REGIS_MAX_WORKERS",
    show_envvar=True,
    help="Maximum number of analyzers to run in parallel. Use 1 for serial execution.",
)
@click.option(
    "--tool-timeout",
    default=300,
    show_default=True,
    type=click.IntRange(min=1),
    envvar="REGIS_TOOL_TIMEOUT",
    show_envvar=True,
    help="Seconds allowed to syft, grype, trufflehog and the image copy. "
    "Raise it for large images or slow links.",
)
@click.option(
    "--markdown",
    "markdown",
    is_flag=True,
    default=False,
    help="Also emit a Markdown summary report (report.md).",
)
@click.option(
    "--sarif",
    "sarif",
    is_flag=True,
    default=False,
    help="Also emit a SARIF report of playbook verdicts (report.sarif).",
)
@click.option(
    "--merge-meta",
    "merge_meta",
    is_flag=True,
    default=False,
    help="Merge --meta values into existing metadata instead of replacing (only with --rerun).",
)
@click.option(
    "--allow-remote-templates",
    "allow_remote_templates",
    is_flag=True,
    default=False,
    envvar="REGIS_ALLOW_REMOTE_TEMPLATES",
    show_envvar=True,
    help=(
        "Render presentation templates that a playbook names by remote URL. "
        "Off by default: their files are rendered by Cookiecutter outside any sandbox. "
        "Hooks never run either way."
    ),
)
@click.pass_context
@_traced
def analyze(
    ctx: click.Context,
    url: str,
    analyzer_names: tuple[str, ...],
    skip_analyzers: tuple[str, ...],
    playbook_paths: tuple[str, ...],
    output_template: str | None,
    output_dir_template: str | None,
    pretty: bool,
    html_single: bool,
    sections: str,
    theme: str,
    meta: tuple[str, ...],
    meta_schema_paths: tuple[Path, ...],
    source_paths: tuple[Path, ...],
    vex_paths: tuple[Path, ...],
    meta_advisory: bool,
    auth: tuple[str, ...],
    cache: bool,
    platform: str | None = None,
    fail: bool = False,
    fail_level: str = "critical",
    max_workers: int = 4,
    tool_timeout: int = 300,
    rerun: str | None = None,
    report_dir: Path | None = None,
    markdown: bool = False,
    sarif: bool = False,
    merge_meta: bool = False,
    allow_remote_templates: bool = False,
    allow_unsigned_playbook: bool = False,
) -> None:
    """Analyze a Docker image and evaluate playbooks.

    URL can be a Docker Hub URL (e.g. https://hub.docker.com/r/library/nginx),
    a bare image reference (nginx:latest), or a private registry URL.

    Runs analyzers and evaluates one or more playbooks against the results.
    """
    quiet = bool(ctx.obj and ctx.obj.get("quiet"))
    # --rerun / --report mutual dependency validation
    if rerun and not report_dir:
        raise click.UsageError("--rerun requires --report")
    if report_dir and not rerun:
        raise click.UsageError("--report requires --rerun")

    # Pulled, verified and loaded once: the copy that selects the analyzers is the
    # copy that judges, and an oci:// reference becomes its local bundle.
    playbook_paths, playbooks = _prepare_playbooks(
        playbook_paths, allow_unsigned=allow_unsigned_playbook, quiet=quiet
    )

    # --rerun: patch an existing report and replay playbook evaluation
    if rerun and report_dir:
        from regis.core.domain.analyzers.metadata import MetadataAnalyzer

        if rerun != MetadataAnalyzer.name:
            all_analyzers = _discover_analyzers()
            if rerun not in all_analyzers:
                available = ", ".join(sorted(all_analyzers))
                raise click.ClickException(
                    f"Unknown analyzer '{rerun}'. Available: {available}"
                )

        report_path = (report_dir / "report.json").resolve()
        if not report_path.exists():
            raise click.ClickException(f"Report not found: {report_path}")

        # what is patched and judged again must be a report: the schema says so, not
        # the keys. The verdict it carries is dropped, not checked: an older one has
        # an older structure.
        existing_report = unjudged(json.loads(report_path.read_text(encoding="utf-8")))
        ensure_schema_version(existing_report)
        validate_report(existing_report)
        request = existing_report["request"]
        telemetry.set_image(
            request["registry"],
            request["repository"],
            request.get("digest"),
            request.get("tag"),
        )

        metadata_dict = _parse_meta(meta)
        # The metadata the patched report will carry: what an analyzer reads from
        # analyzers.<name> must be what the report shows and what was validated.
        existing_meta = existing_report.get("metadata") or {}
        if not metadata_dict:
            effective_meta = existing_meta
        elif merge_meta:
            effective_meta = _deep_merge(existing_meta, metadata_dict)
        else:
            effective_meta = metadata_dict

        def validate_metadata() -> tuple[dict[str, Any], dict[str, Any]]:
            schemas = _resolve_meta_schemas(
                playbook_paths, meta_schema_paths, has_meta=bool(meta), quiet=quiet
            )
            return _metadata_result(effective_meta, schemas, advisory=meta_advisory)

        if rerun == MetadataAnalyzer.name:
            result, producer = validate_metadata()
        else:
            from regis.adapters.driven.registry.auth import resolve_credentials

            ref = parse_image_url(url) if url else None
            if ref is None:
                raise click.UsageError(
                    "--rerun for non-metadata analyzers requires a URL argument"
                )
            username, password = resolve_credentials(
                ref.registry, list(auth) if auth else None
            )
            image = ImageReference(
                registry=ref.registry,
                repository=ref.repository,
                tag=ref.tag,
                platform=platform,
            )
            use_case = build_analyze_image(
                username,
                password,
                tool_timeout=tool_timeout,
                auths=list(auth) if auth else None,
                vex_documents=_load_vex(vex_paths),
            )
            result = use_case.run_one(image, all_analyzers[rerun], effective_meta)
            producer = use_case.producer_of(
                all_analyzers[rerun], result, effective_meta
            )
            if metadata_dict:
                # New --meta values are validated as in a full run, so an invalid
                # one still exits 3 instead of hiding behind the old result.
                existing_report = with_result(
                    existing_report, MetadataAnalyzer.name, *validate_metadata()
                )

        existing_report = with_result(existing_report, rerun, result, producer)
        if metadata_dict:
            existing_report = with_metadata(existing_report, effective_meta)

        formats = ["json"]
        if markdown:
            formats.append("md")
        if sarif:
            formats.append("sarif")
        judged = _judge(
            existing_report,
            playbooks,
            formats=formats,
            output_dir_template=str(report_dir.resolve()),
            output_template="report.{format}",
            pretty=pretty,
            allow_remote_templates=allow_remote_templates,
        )
        _conclude(judged, fail=fail, fail_level=fail_level, quiet=quiet)
        return

    # Normal analysis flow requires a URL
    if not url:
        raise click.UsageError("URL argument is required")

    try:
        ref = parse_image_url(url)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc

    _info(
        f"Analyzing {ref.repository}:{ref.tag} on {ref.registry}",
        quiet=quiet,
    )

    from regis.adapters.driven.registry.auth import resolve_credentials

    username, password = resolve_credentials(ref.registry, list(auth) if auth else None)
    telemetry.set_image(ref.registry, ref.repository, ref.tag)
    client = RegistryClient(
        registry=ref.registry,
        repository=ref.repository,
        username=username,
        password=password,
    )

    try:
        raw_digest = client.get_digest(ref.tag)
        digest = raw_digest.replace(":", "-") if raw_digest else ref.tag
        telemetry.set_image(ref.registry, ref.repository, raw_digest, ref.tag)
    except Exception as exc:
        # Any error here, a refused connection included, comes from the registry.
        telemetry.report_failure("registry", type(exc).__name__)
        logger.debug("Failed to fetch digest: %s", exc)
        digest = ref.tag

    formats = ["json"]
    if html_single:
        formats.append("html")
    if markdown:
        formats.append("md")
    if sarif:
        formats.append("sarif")

    if sections != "all" and not html_single:
        _info("  Warning: --sections has no effect without --html.", quiet=quiet)

    dir_tmpl = output_dir_template or "reports/{registry}/{repository}/{digest}"
    file_tmpl = output_template or "report.{format}"

    selected = _select_analyzers(analyzer_names, skip_analyzers, playbooks, quiet=quiet)
    metadata_dict = _parse_meta(meta)
    meta_schemas = _resolve_meta_schemas(
        playbook_paths, meta_schema_paths, has_meta=bool(meta), quiet=quiet
    )

    def _finish(report: Mapping[str, Any]) -> None:
        judged = _judge(
            report,
            playbooks,
            formats=formats,
            output_dir_template=dir_tmpl,
            output_template=output_template,
            theme=theme,
            pretty=pretty,
            sections=sections,
            allow_remote_templates=allow_remote_templates,
        )
        _conclude(judged, fail=fail, fail_level=fail_level, quiet=quiet)

    cached: dict[str, Any] | None = None
    if cache:
        location: dict[str, Any] = {
            "request": {
                "registry": ref.registry,
                "repository": ref.repository,
                "tag": ref.tag,
                "digest": digest,
            }
        }
        # The cache is keyed by digest alone. A report cached under another playbook,
        # or with fewer analyzers, may lack what the playbooks about to judge it read.
        cached = _read_cache(
            format_output_path(dir_tmpl, location, "json")
            / format_output_path(file_tmpl, location, "json"),
            selected
            if analyzer_names or playbook_paths
            else _read_by_default_playbook(selected),
            metadata=metadata_dict,
            has_vex=bool(vex_paths),
            has_sources=bool(source_paths),
            quiet=quiet,
        )

    if cached is not None:
        from regis.core.domain.analyzers.document import DocumentAnalyzer
        from regis.core.domain.analyzers.metadata import MetadataAnalyzer

        # What reads the call rather than the image is this call's, as in a full run.
        cached = without_result(cached, DocumentAnalyzer.name)
        cached = with_metadata(cached, metadata_dict)
        if MetadataAnalyzer.name in selected:
            result, producer = _metadata_result(
                metadata_dict, meta_schemas, advisory=meta_advisory
            )
            cached = with_result(cached, MetadataAnalyzer.name, result, producer)
        else:
            cached = without_result(cached, MetadataAnalyzer.name)
        _finish(cached)
        return

    effective_workers = min(max_workers, len(selected))
    _info(
        f"  Running {len(selected)} analyzer(s) with {effective_workers} worker(s)...",
        quiet=quiet,
    )
    name_width = max((len(n) for n in selected), default=12)

    def _on_progress(outcome: AnalyzerOutcome) -> None:
        timing = f"({outcome.elapsed:.1f}s)"
        if outcome.error_type is None:
            _info(f"  ✓ {outcome.name:<{name_width}}  {timing}", quiet=quiet)
            return
        label = _ERROR_LABEL.get(outcome.error_type, "error")
        click.echo(
            click.style(
                f"  ✗ {outcome.name:<{name_width}}  {timing}  {label} — {outcome.error_message}",
                fg="red",
            ),
            err=True,
        )

    image = ImageReference(
        registry=ref.registry,
        repository=ref.repository,
        tag=ref.tag,
        platform=platform,
    )

    use_case = build_analyze_image(
        username,
        password,
        tool_timeout=tool_timeout,
        auths=list(auth) if auth else None,
        vex_documents=_load_vex(vex_paths),
    )
    try:
        report = use_case.analyze(
            image,
            selected,
            url=url,
            digest=digest,
            metadata=metadata_dict or None,
            meta_schema_paths=meta_schemas,
            meta_advisory=meta_advisory,
            sources=_load_sources(source_paths),
            max_workers=effective_workers,
            on_progress=_on_progress,
        )
    except AnalyzerError as exc:
        raise click.ClickException(str(exc)) from exc
    _finish(report)


@click.command(name="evaluate")
@click.argument("input_path", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "-p",
    "--playbook",
    "playbook_paths",
    multiple=True,
    help=(
        "Playbook to evaluate: a local YAML/JSON file or bundle directory, or a "
        "signed oci:// artifact. Can be repeated."
    ),
)
@click.option(
    "--allow-unsigned-playbook",
    "allow_unsigned_playbook",
    is_flag=True,
    default=False,
    envvar="REGIS_ALLOW_UNSIGNED_PLAYBOOK",
    show_envvar=True,
    help=_ALLOW_UNSIGNED_HELP,
)
@click.option(
    "-o",
    "--output",
    "output_template",
    help="Output filename template (e.g. 'report.{format}').",
)
@click.option(
    "-D",
    "--output-dir",
    "output_dir_template",
    help="Base directory template for output files.",
    default="reports/dry-run/{timestamp}",
)
@click.option(
    "--pretty/--no-pretty",
    default=True,
    help="Pretty-print the JSON output (default: on).",
)
@click.option(
    "--html",
    "html_single",
    is_flag=True,
    default=False,
    help="Generate a self-contained single-file HTML report (report.html).",
)
@click.option(
    "--sections",
    "sections",
    default="all",
    help=(
        "Sections to include in the HTML report: 'all' (default), 'summary', "
        "or comma-separated analyzer slugs (e.g. 'cve,hadolint'). "
        "Only applies to --html."
    ),
)
@click.option(
    "--theme",
    default="default",
    type=click.Choice(["default"], case_sensitive=False),
    help="Theme to use for HTML report (default: default).",
)
@click.option(
    "--sarif",
    "sarif",
    is_flag=True,
    default=False,
    help="Also emit a SARIF report of playbook verdicts (report.sarif).",
)
@click.option(
    "--allow-remote-templates",
    "allow_remote_templates",
    is_flag=True,
    default=False,
    envvar="REGIS_ALLOW_REMOTE_TEMPLATES",
    show_envvar=True,
    help=(
        "Render presentation templates that a playbook names by remote URL. "
        "Off by default: their files are rendered by Cookiecutter outside any sandbox. "
        "Hooks never run either way."
    ),
)
@click.option(
    "--max-age",
    "max_age",
    default="24h",
    show_default=True,
    metavar="DURATION",
    help=(
        "Warn about a replayed result that depends on the date, or on a database, "
        "older than this (e.g. 90m, 24h, 7d). The replay goes on."
    ),
)
def evaluate_cmd(
    input_path: str,
    playbook_paths: tuple[str, ...],
    output_template: str | None,
    output_dir_template: str | None,
    pretty: bool,
    theme: str,
    html_single: bool = False,
    sections: str = "all",
    sarif: bool = False,
    allow_remote_templates: bool = False,
    max_age: str = "24h",
    allow_unsigned_playbook: bool = False,
) -> None:
    """Evaluate playbooks against an existing analysis report (dry-run).

    This command loads an existing JSON report produced by 'analyze' and
    re-runs the playbook evaluation engine against it. It warns about each
    result whose dependency (the date, a database) is older than --max-age.
    """
    try:
        max_age_delta = parse_duration(max_age)
    except ValueError as exc:
        raise click.BadParameter(str(exc), param_hint="--max-age") from exc

    try:
        data = json.loads(Path(input_path).read_text(encoding="utf-8"))
    except Exception as exc:
        raise click.ClickException(f"Failed to load input file: {exc}") from exc

    if "results" in data:
        analysis_report = data
        ensure_schema_version(analysis_report)
    else:
        raise click.ClickException(
            "Input file does not appear to be a regis report (missing 'results' key)."
        )

    formats = ["json"]
    if html_single:
        formats.append("html")
    if sarif:
        formats.append("sarif")

    if sections != "all" and not html_single:
        click.echo("  Warning: --sections has no effect without --html.", err=True)

    _, playbooks = _prepare_playbooks(
        playbook_paths, allow_unsigned=allow_unsigned_playbook, quiet=False
    )
    for message in aged_warnings(analysis_report, max_age=max_age_delta):
        click.echo(f"  Warning: {message}", err=True)
    _judge(
        analysis_report,
        playbooks,
        formats=formats,
        output_dir_template=output_dir_template or "reports/dry-run/{timestamp}",
        output_template=output_template,
        theme=theme,
        pretty=pretty,
        sections=sections,
        allow_remote_templates=allow_remote_templates,
    )


@click.command(name="list")
def list_analyzers() -> None:
    """List all available analyzers."""
    all_analyzers = _discover_analyzers()
    if not all_analyzers:
        click.echo("No analyzers found.")
        return

    for name, cls in sorted(all_analyzers.items()):
        analyzer = cls()
        click.echo(f"  {name:12s}  {analyzer.__class__.__doc__ or ''}")
