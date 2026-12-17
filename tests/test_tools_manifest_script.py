"""scripts/tools_manifest.py: mise.lock is copied into the tools manifest (local ADR 0022)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location(
        "tools_manifest", ROOT / "scripts" / "tools_manifest.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["tools_manifest"] = module
    spec.loader.exec_module(module)
    return module


MISE_TOML = {"tools": {"github:x/dockle": {"version": "2.0.0", "bin": "dockle"}}}


def _lock(version: str = "2.0.0", amd64_url: str | None = None) -> dict:
    def platform(arch: str, alt: str, sha: str) -> dict:
        return {
            "checksum": f"sha256:{sha * 64}",
            "url": f"https://e.x/v{version}/dockle_{version}_Linux-{alt}.tar.gz",
        }

    amd64 = platform("amd64", "64bit", "a")
    if amd64_url:
        amd64["url"] = amd64_url
    return {
        "tools": {
            "github:x/dockle": [
                {
                    "version": version,
                    "platforms.linux-x64": amd64,
                    "platforms.linux-arm64": platform("arm64", "ARM64", "b"),
                }
            ]
        }
    }


def _manifest() -> dict:
    return {
        "tools": {
            "dockle": {
                "version": "1.0.0",
                "url_template": "https://e.x/v{version}/dockle_{version}_Linux-{arch_alt}.tar.gz",
                "arch_alt": {"amd64": "64bit", "arm64": "ARM64"},
                "sha256": {"amd64": "0" * 64, "arm64": "0" * 64},
            }
        }
    }


def test_sync_copies_version_and_checksums(script) -> None:
    manifest = _manifest()
    assert script.sync(MISE_TOML, _lock(), manifest) == []
    tool = manifest["tools"]["dockle"]
    assert tool["version"] == "2.0.0"
    assert tool["sha256"] == {"amd64": "a" * 64, "arm64": "b" * 64}


def test_sync_merges_the_per_platform_entries_mise_writes(script) -> None:
    lock = _lock()
    entry = lock["tools"]["github:x/dockle"][0]
    arm64 = {
        "version": "2.0.0",
        "platforms.linux-arm64": entry.pop("platforms.linux-arm64"),
    }
    lock["tools"]["github:x/dockle"].append(arm64)
    manifest = _manifest()
    assert script.sync(MISE_TOML, lock, manifest) == []
    assert manifest["tools"]["dockle"]["sha256"] == {
        "amd64": "a" * 64,
        "arm64": "b" * 64,
    }
    arm64["version"] = "3.0.0"
    assert "2 versions" in script.sync(MISE_TOML, lock, _manifest())[0]


def test_sync_refuses_a_url_the_template_does_not_render(script) -> None:
    manifest = _manifest()
    errors = script.sync(MISE_TOML, _lock(amd64_url="https://e.x/other"), manifest)
    assert len(errors) == 1 and "fix url_template" in errors[0]
    assert manifest["tools"]["dockle"]["version"] == "1.0.0"


def test_sync_reports_a_tool_mise_does_not_pin(script) -> None:
    errors = script.sync({"tools": {"gitleaks": "8.0.0"}}, _lock(), _manifest())
    assert errors == ["dockle: no tool in mise.toml has bin = 'dockle'"]


def test_sync_reports_a_missing_lock_entry(script) -> None:
    assert "expected 1" in script.sync(MISE_TOML, {"tools": {}}, _manifest())[0]


def test_sync_reports_a_missing_platform_and_a_foreign_checksum(script) -> None:
    lock = _lock()
    entry = lock["tools"]["github:x/dockle"][0]
    del entry["platforms.linux-arm64"]
    entry["platforms.linux-x64"]["checksum"] = "blake3:abc"
    errors = script.sync(MISE_TOML, lock, _manifest())
    assert any("no linux-arm64 entry" in e for e in errors)
    assert any("is not sha256" in e for e in errors)


def test_main_check_and_write(script, tmp_path, monkeypatch) -> None:
    toml = tmp_path / "mise.toml"
    toml.write_text(
        '[tools."github:x/dockle"]\nversion = "2.0.0"\nbin = "dockle"\n',
        encoding="utf-8",
    )
    lock = tmp_path / "mise.lock"
    lock.write_text(
        '[[tools."github:x/dockle"]]\nversion = "2.0.0"\n'
        '[tools."github:x/dockle"."platforms.linux-x64"]\n'
        f'checksum = "sha256:{"a" * 64}"\n'
        'url = "https://e.x/v2.0.0/dockle_2.0.0_Linux-64bit.tar.gz"\n'
        '[tools."github:x/dockle"."platforms.linux-arm64"]\n'
        f'checksum = "sha256:{"b" * 64}"\n'
        'url = "https://e.x/v2.0.0/dockle_2.0.0_Linux-ARM64.tar.gz"\n',
        encoding="utf-8",
    )
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(
        "tools:\n"
        "  dockle:\n"
        "    version: 1.0.0  # kept comment\n"
        '    url_template: "https://e.x/v{version}/dockle_{version}_Linux-{arch_alt}.tar.gz"\n'
        "    arch_alt:\n"
        "      amd64: 64bit\n"
        "      arm64: ARM64\n"
        "    sha256:\n"
        f"      amd64: {'0' * 64}\n"
        f"      arm64: {'0' * 64}\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(script, "MISE_TOML", toml)
    monkeypatch.setattr(script, "MISE_LOCK", lock)
    monkeypatch.setattr(script, "MANIFEST", manifest)

    assert script.main(["--check"]) == 1
    assert script.main([]) == 0
    text = manifest.read_text(encoding="utf-8")
    assert "version: 2.0.0  # kept comment" in text
    assert "a" * 64 in text and "b" * 64 in text
    assert script.main(["--check"]) == 0

    lock.write_text(lock.read_text().replace("Linux-64bit", "Linux-x86_64"))
    assert script.main([]) == 1
