"""Data context utilities for the playbook evaluation engine.

Provides:
- ``_flatten``         — flatten a nested dict into dot-separated keys
- ``_build_context``   — build (raw_context, nested_context) from a report
- ``NamedList``        — list with slug/name-based access
- ``MissingDataTracker`` — dict that tracks missing-key accesses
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


def _is_optional_namespace(full_key: str) -> bool:
    """Keys under the user-supplied ``metadata`` namespace are optional.

    Their absence is a legitimate, testable state (via is_set/is_empty), not a
    "an analyzer did not run" condition, so it must not mark a rule incomplete.
    """
    return full_key == "metadata" or full_key.startswith("metadata.")


def _track(val: Any, full_key: str, root: MissingDataTracker) -> Any:
    """Wrap containers so access below them is tracked too."""
    if isinstance(val, dict):
        return MissingDataTracker(val, full_key, root)
    if isinstance(val, list):
        return _TrackedList(val, full_key, root)
    return val


class _TrackedList(list):
    """A list whose indexed access is tracked like a dict key (``platforms.0.user``)."""

    def __init__(self, data: list[Any], path: str, root: MissingDataTracker):
        super().__init__(data)
        self.path = path
        self.root = root

    def __getitem__(self, index: Any) -> Any:
        if not isinstance(index, int):
            return super().__getitem__(
                index
            )  # slices; str raises TypeError as list does
        full_key = f"{self.path}.{index}"
        self.root.accessed_keys.add(full_key)
        try:
            val = super().__getitem__(index)
        except IndexError:
            self.root._mark_missing(full_key)
            raise
        if val is None:
            self.root._mark_missing(full_key)
            return None
        return _track(val, full_key, self.root)


class MissingDataTracker(dict):
    """A dictionary wrapper that tracks which keys were accessed and if they were missing."""

    def __init__(
        self,
        data: dict[str, Any],
        path: str = "",
        root_tracker: MissingDataTracker | None = None,
    ):
        super().__init__(data)
        self.missing_accessed = False
        self.path = path
        self.accessed_keys: set[str]  # declared here; assigned in both branches below
        self.missing_keys: list[str]  # required keys found absent, in access order
        # If this is a nested tracker, share the root tracker's key collections
        if root_tracker:
            self.root = root_tracker
            self.accessed_keys = root_tracker.accessed_keys
            self.missing_keys = root_tracker.missing_keys
        else:
            self.root = self
            self.accessed_keys = set()
            self.missing_keys = []

    def _mark_missing(self, full_key: str) -> None:
        """Record a required key as missing (optional namespaces are ignored)."""
        if _is_optional_namespace(full_key):
            return
        self.root.missing_accessed = True
        if full_key not in self.missing_keys:
            self.missing_keys.append(full_key)

    def __getitem__(self, key: str) -> Any:
        full_key = f"{self.path}.{key}" if self.path else key
        self.accessed_keys.add(full_key)
        try:
            val = super().__getitem__(key)
        except KeyError:
            self._mark_missing(full_key)
            raise

        if val is None:
            self._mark_missing(full_key)
            return None

        return _track(val, full_key, self.root)

    def get(self, key: str, default: Any = None) -> Any:
        try:
            return self[key]
        except KeyError:
            return default

    def __contains__(self, key: object) -> bool:
        if isinstance(key, str):
            full_key = f"{self.path}.{key}" if self.path else key
            self.accessed_keys.add(full_key)
        if not super().__contains__(key):
            if isinstance(key, str):
                self._mark_missing(f"{self.path}.{key}" if self.path else key)
            else:
                self.root.missing_accessed = True
            return False
        return True
