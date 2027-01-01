"""Click-free core playbook runner and report validator.

This module is part of the hexagonal core (``core.application`` layer) and
must never import ``click``.  The driving CLI adapter in
``regis.utils.report`` wraps these functions and translates
:class:`~regis.core.domain.errors.PlaybookError` into
``click.ClickException`` at the process boundary.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from importlib import resources
from pathlib import Path
from typing import Any

import jsonschema

from regis.core.domain.errors import PlaybookError
from regis.core.model.report import REPORT_SCHEMA_VERSION

# Base of the published schema ``$id``; every GitHub-hosted ``$id`` under
# ``regis/schemas`` must start with it (tests/core/test_playbook_runner.py).
SCHEMAS_BASE_URI = (
    "https://raw.githubusercontent.com/SNCFdevelopers/regis/main/regis/schemas/"
)

#: The report keys a judgment writes, or wrote: up to ``schemaVersion`` 7, the top
#: level also copied the first playbook. A report judged again loses them all.
_VERDICT_KEYS = frozenset(
    {
        "playbooks",
        "links",
        "playbook",
        "rules",
        "rules_summary",
        "tier",
        "tier_id",
        "badges",
    }
)


def _load(pb_path: str) -> dict[str, Any]:
    """Load one playbook, turning every loading failure into a PlaybookError."""
    from regis.core.domain.playbook.engine import load_playbook
    from regis.core.domain.playbook.loader import PlaybookVersionError

    try:
        return load_playbook(pb_path)
    except PlaybookVersionError as exc:
        raise PlaybookError(f"Failed to load playbook '{pb_path}': {exc}") from exc
    except jsonschema.ValidationError as exc:
        raise PlaybookError(
            f"Playbook '{pb_path}' failed schema validation: {exc.message}"
        ) from exc
    except OSError as exc:
        raise PlaybookError(f"Failed to read playbook '{pb_path}': {exc}") from exc


def unjudged(report: Mapping[str, Any]) -> dict[str, Any]:
    """Return *report* without its verdict: what an analysis alone had written.

    A report of an earlier ``schemaVersion`` matches the current schema only so.
    """
    return {k: v for k, v in report.items() if k not in _VERDICT_KEYS}


def default_playbook_paths() -> tuple[str, ...]:
    """Return the path of the built-in playbook, evaluated when none is given."""
    default_pb = resources.files("regis") / "playbooks" / "default"
    return (str(default_pb),) if default_pb.is_dir() else ()


def load_playbooks(
    playbook_paths: tuple[str, ...],
    sources: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """Load the given playbooks once, keyed by the path they were given as.

    Pass the result to :func:`run_playbooks` as ``preloaded`` so that what was
    read to prepare a run is what the run evaluates, without a second read.

    Args:
        playbook_paths: Local playbook files or bundle directories.
        sources: Where a path came from, by path, when it was pulled from a
            registry: ``{uri, digest, signer}``. The playbook's result carries it.

    Raises:
        PlaybookError: When a playbook cannot be loaded or fails validation.
    """
    loaded = {path: _load(path) for path in playbook_paths}
    for path, source in (sources or {}).items():
        if path in loaded:
            loaded[path]["source"] = dict(source)
    return loaded


def run_playbooks(
    playbook_paths: tuple[str, ...],
    analysis_report: Mapping[str, Any],
    *,
    on_progress: Callable[[str], None] | None = None,
    preloaded: Mapping[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Load and evaluate playbooks, returning the merged final report dict.

    Args:
        playbook_paths: Local playbook files or bundle directories.
            When empty, the built-in default playbook is used.
        analysis_report: The analyzer output envelope to evaluate against.
        on_progress: Optional callback invoked with a progress message string
            for each notable step (playbook load, score summary).
            Replaces click echoes — callers provide their own sink.
        preloaded: Playbooks already loaded by :func:`load_playbooks`, by path.
            A path found there is not loaded again.

    Returns:
        A copy of ``analysis_report`` whose verdict keys come from these playbooks
        alone: a verdict it already carried is dropped. ``playbooks`` holds one
        result per playbook, in order, and ``links`` the links of them all.

    Raises:
        PlaybookError: When a playbook cannot be loaded, fails schema
            validation, or the path does not exist.
    """
    from regis.core.domain.playbook.engine import evaluate

    def _progress(msg: str) -> None:
        if on_progress is not None:
            on_progress(msg)

    resolved_paths = playbook_paths or default_playbook_paths()
    final_report = unjudged(analysis_report)
    # What is written has the current structure, whatever version was read. A later
    # version is kept: it is not this regis's to lower.
    read_version = final_report.get("schemaVersion")
    if not isinstance(read_version, int) or read_version < REPORT_SCHEMA_VERSION:
        final_report["schemaVersion"] = REPORT_SCHEMA_VERSION

    playbook_results: list[dict[str, Any]] = []

    for pb_path in resolved_paths:
        pb_def = (preloaded or {}).get(pb_path) or _load(pb_path)
        shown = (pb_def.get("source") or {}).get("uri", pb_path)
        _progress(f"  Evaluating playbook: {shown}...")

        pb_result = evaluate(pb_def, final_report, source_name=Path(pb_path).stem)
        playbook_results.append(pb_result)

        rs = pb_result.get("rules_summary", {})
        passed_rules = rs.get("passed", [])
        total_rules = rs.get("total", [])
        passed_count = (
            len(passed_rules) if isinstance(passed_rules, list) else passed_rules
        )
        total_count = len(total_rules) if isinstance(total_rules, list) else total_rules
        rules_score = rs.get("score", pb_result.get("score", 0))
        _progress(f"    ({passed_count}/{total_count} rules passed, {rules_score}%)\n")

    if playbook_results:
        final_report["playbooks"] = playbook_results

    all_links: list[dict[str, Any]] = []
    for pb_res in playbook_results:
        for link_def in pb_res.get("links", []):
            if link_def not in all_links:
                all_links.append(link_def)

    if all_links:
        final_report["links"] = all_links

    return final_report


def validate_report(report: dict[str, Any]) -> None:
    """Validate a final report against the regis JSON Schema.

    Args:
        report: The report dict to validate.

    Raises:
        PlaybookError: When the report fails schema validation.
    """
    from referencing import Registry, Resource

    schemas_dir = resources.files("regis.schemas")
    registry: Any = Registry()
    report_schema = None
    base_uri = SCHEMAS_BASE_URI

    def _get_all_schemas(node: Any, prefix: str = "") -> list[tuple[str, Any]]:
        found = []
        for item in node.iterdir():
            rel_path = f"{prefix}/{item.name}" if prefix else item.name
            if item.is_dir():
                found.extend(_get_all_schemas(item, rel_path))
            elif item.name.endswith(".json"):
                found.append((rel_path, item))
        return found

    for rel_path, schema_file in _get_all_schemas(schemas_dir):
        schema_data = json.loads(schema_file.read_text(encoding="utf-8"))
        resource = Resource.from_contents(schema_data)

        registry = registry.with_resource(uri=rel_path, resource=resource)
        registry = registry.with_resource(uri=schema_file.name, resource=resource)
        registry = registry.with_resource(uri=base_uri + rel_path, resource=resource)
        registry = registry.with_resource(
            uri=base_uri + schema_file.name, resource=resource
        )

        if "$id" in schema_data:
            registry = registry.with_resource(uri=schema_data["$id"], resource=resource)

        if schema_file.name == "report.schema.json":
            report_schema = schema_data

    if report_schema:
        from jsonschema.validators import validator_for

        try:
            validator_cls = validator_for(report_schema)
            validator = validator_cls(report_schema, registry=registry)
            validator.validate(instance=report)
        except jsonschema.ValidationError as exc:
            raise PlaybookError(
                f"Report schema validation failed: {exc.message}"
            ) from exc
