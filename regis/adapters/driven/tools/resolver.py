"""Find a scanner binary on the PATH, or fetch it through the tools manifest."""

from __future__ import annotations

import shutil
from functools import lru_cache

from regis.core.domain.errors import ToolError


@lru_cache(maxsize=1)
def _default_fetcher():
    from regis.adapters.driven.tools.fetcher import ToolFetcher
    from regis.adapters.driven.tools.progress import click_reporter

    return ToolFetcher(on_event=click_reporter)


@lru_cache(maxsize=1)
def _manifest_names() -> frozenset[str]:
    from regis.adapters.driven.tools.manifest import load_manifest

    return frozenset(load_manifest().keys())


def _in_manifest(name: str) -> bool:
    return name in _manifest_names()


def find_tool(name: str) -> str | None:
    """Return the path :func:`ensure_tool` would run for *name*, without downloading.

    None when the tool is neither on the PATH nor already fetched.
    """
    found = shutil.which(name)
    if found:
        return found
    if _in_manifest(name):
        cached = _default_fetcher().cached_path(name)
        return str(cached) if cached else None
    return None


def ensure_tool(name: str, install_hint: str | None = None) -> str:
    """Return absolute path to *name*, downloading via the manifest if needed.

    Resolution:
      1. ``shutil.which(name)`` (host PATH, full image, dev install).
      2. If *name* is in the tools manifest, delegate to
         :class:`regis.adapters.driven.tools.fetcher.ToolFetcher`.
      3. Otherwise raise :class:`~regis.core.domain.errors.ToolError`.
    """
    found = shutil.which(name)
    if found:
        return found
    if _in_manifest(name):
        from regis.adapters.driven.tools.fetcher import ToolFetchError

        try:
            return str(_default_fetcher().ensure(name))
        except ToolFetchError as exc:
            raise ToolError(str(exc)) from exc
    message = f"'{name}' not found in PATH. Please install it."
    if install_hint:
        message = f"{message}\n\n{install_hint}"
    raise ToolError(message)
