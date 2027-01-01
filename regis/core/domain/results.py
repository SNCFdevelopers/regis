"""Change one result of a stored report, its producer with it.

``--rerun`` and ``--cache`` start from a report that exists already. Both return
a new report: what they were given stays as it was.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def with_result(
    report: Mapping[str, Any],
    name: str,
    result: Mapping[str, Any],
    producer: Mapping[str, Any],
) -> dict[str, Any]:
    """Return *report* where *result* and its *producer* stand under *name*.

    The other results keep their producers. A report written before producers
    existed gets none: one entry alone would read as if the other results had no
    producer to name.
    """
    changed = {**report, "results": {**(report.get("results") or {}), name: result}}
    if isinstance(report.get("producers"), Mapping):
        changed["producers"] = {**report["producers"], name: producer}
    return changed


def without_result(report: Mapping[str, Any], name: str) -> dict[str, Any]:
    """Return *report* without the result of *name*, nor its producer."""
    changed = dict(report)
    for key in ("results", "producers"):
        if isinstance(report.get(key), Mapping):
            changed[key] = {k: v for k, v in report[key].items() if k != name}
    return changed


def with_metadata(
    report: Mapping[str, Any], metadata: Mapping[str, Any] | None
) -> dict[str, Any]:
    """Return *report* carrying *metadata*, or none at all when it is empty."""
    changed = {k: v for k, v in report.items() if k != "metadata"}
    if metadata:
        changed["metadata"] = metadata
    return changed


def inputs_differ(
    report: Mapping[str, Any],
    *,
    metadata: Mapping[str, Any],
    has_vex: bool,
    has_sources: bool,
) -> str | None:
    """Why the results of *report* do not answer this call, or ``None`` when they do.

    A result is only worth the inputs it was produced with: the ``analyzers.*``
    metadata, the ``--vex`` documents and the ``--source`` declarations.
    """
    if has_sources:
        return "--source is read on every run"
    if has_vex:
        return "--vex is read on every run"
    cve = (report.get("results") or {}).get("cve") or {}
    documents = (cve.get("vex") or {}).get("documents") or []
    if any(document.get("source") == "file" for document in documents):
        return "its findings were set aside by a --vex document this call does not pass"
    was = (report.get("metadata") or {}).get("analyzers") or {}
    if was != (metadata.get("analyzers") or {}):
        return "its analyzers.* metadata differ"
    return None
