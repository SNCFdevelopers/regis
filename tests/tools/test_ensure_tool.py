from __future__ import annotations

import shutil

import pytest

from regis.core.domain.errors import ToolError


def test_ensure_tool_returns_path_when_on_path(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _n: "/usr/local/bin/grype")
    from regis.adapters.driven.tools.resolver import ensure_tool

    assert ensure_tool("grype") == "/usr/local/bin/grype"


def test_ensure_tool_delegates_to_fetcher_when_in_manifest(monkeypatch, tmp_path):
    monkeypatch.setattr(shutil, "which", lambda _n: None)
    calls = {}

    class FakeFetcher:
        def __init__(self):
            pass

        def ensure(self, name):
            calls["name"] = name
            return tmp_path / name

    from regis.adapters.driven.tools import resolver as proc

    monkeypatch.setattr(proc, "_default_fetcher", lambda: FakeFetcher())
    monkeypatch.setattr(proc, "_in_manifest", lambda n: True)

    assert proc.ensure_tool("grype") == str(tmp_path / "grype")
    assert calls["name"] == "grype"


def test_ensure_tool_unknown_tool_raises_tool_error(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _n: None)
    from regis.adapters.driven.tools import resolver as proc

    monkeypatch.setattr(proc, "_in_manifest", lambda n: False)
    with pytest.raises(ToolError, match="not found"):
        proc.ensure_tool("zorglub")
