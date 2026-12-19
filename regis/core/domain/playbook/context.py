"""Data context utilities for the playbook evaluation engine.

Provides:
- ``_flatten``         — flatten a nested dict into dot-separated keys
- ``_build_context``   — build (raw_context, nested_context) from a report
- ``NamedList``        — list with slug/name-based access
"""

from __future__ import annotations

from typing import Any


def _flatten(data: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """Flatten a nested dict into dot-separated keys.

    Example::

        {"results": {"tags": {"total_tags": 42}}}
        → {"results.tags.total_tags": 42}
    """
    flat: dict[str, Any] = {}
    for key, value in data.items():
        full_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten(value, full_key))
        else:
            flat[full_key] = value
    return flat


def _build_context(report: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build the two evaluation contexts from a report.

    Returns:
        (raw_context, nested_context) where raw_context is the flattened
        report merged with the original report, and nested_context is the
        original report (used for Jinja2 templates).
    """
    raw_context = _flatten(report)
    raw_context.update(report)
    return raw_context, report


class NamedList(list):
    """A list wrapper that allows item access by index, slug, or normalized name."""

    def __init__(self, data: list[Any]):
        super().__init__(data)
        self._keys: dict[str, Any] = {}
        for item in data:
            if isinstance(item, dict):
                if "slug" in item:
                    self._keys[item["slug"]] = item
                if "name" in item:
                    # Create a normalized name: lowercase, replace spaces/dashes with underscores
                    norm = item["name"].lower().replace(" ", "_").replace("-", "_")
                    self._keys[norm] = item

    def __getitem__(self, key: Any) -> Any:
        # Standard integer index access
        if isinstance(key, int):
            return super().__getitem__(key)

        # String-based access
        if isinstance(key, str):
            # Try interpreting as index first
            try:
                idx = int(key)
                return super().__getitem__(idx)
            except ValueError:
                pass

            # Lookup by slug or normalized name
            if key in self._keys:
                return self._keys[key]

        return super().__getitem__(key)
