"""Copy the versions and checksums of mise.lock into the tools manifest (local ADR 0022).

mise.lock is the single source of the tools regis runs. The manifest keeps what
mise does not know (archive layout, member, cosign policy, URL template) and
takes from the lock, for linux-x64 and linux-arm64:

- ``version``;
- ``sha256``: the checksum of the downloaded asset, archive or binary;
- the URL, which is not copied but checked: the manifest's template, rendered,
  must give the URL the lock holds.

A manifest tool matches the mise tool whose ``bin`` option has its name.

    uv run python scripts/tools_manifest.py           # rewrite manifest.yaml
    uv run python scripts/tools_manifest.py --check   # fail if it is stale
"""

from __future__ import annotations

import argparse
import io
import sys
import tomllib
from pathlib import Path

from ruamel.yaml import YAML

ROOT = Path(__file__).resolve().parent.parent
MISE_TOML = ROOT / "mise.toml"
MISE_LOCK = ROOT / "mise.lock"
MANIFEST = ROOT / "regis" / "adapters" / "driven" / "tools" / "manifest.yaml"

# mise platform -> the arch the manifest and the fetcher use.
PLATFORMS = {"linux-x64": "amd64", "linux-arm64": "arm64"}


class StaleError(Exception):
    pass


def _bins(mise_toml: dict) -> dict[str, str]:
    """Manifest tool name -> mise tool key, from each tool's ``bin`` option."""
    out: dict[str, str] = {}
    for key, spec in mise_toml.get("tools", {}).items():
        if isinstance(spec, dict) and "bin" in spec:
            out[spec["bin"]] = key
    return out


def _render_url(body: dict, version: str, arch: str) -> str:
    arch_alt = (body.get("arch_alt") or {}).get(arch, arch)
    return (
        body["url_template"]
        .replace("{version}", version)
        .replace("{arch_alt}", arch_alt)
        .replace("{arch}", arch)
    )


def sync(mise_toml: dict, mise_lock: dict, manifest: dict) -> list[str]:
    """Update ``manifest`` in place from the lock. Returns the errors found."""
    errors: list[str] = []
    bins = _bins(mise_toml)
    locked = mise_lock.get("tools", {})
    for name, body in manifest["tools"].items():
        key = bins.get(name)
        if key is None:
            errors.append(f"{name}: no tool in mise.toml has bin = {name!r}")
            continue
        # mise writes one entry per platform when asset_pattern differs by platform.
        entries = locked.get(key) or []
        versions = {e["version"] for e in entries}
        if len(versions) != 1:
            errors.append(
                f"{name}: mise.lock holds {len(versions)} versions of {key}, expected 1"
            )
            continue
        entry = {k: v for e in entries for k, v in e.items()}
        version = versions.pop()
        shas: dict[str, str] = {}
        for platform, arch in PLATFORMS.items():
            pinned = entry.get(f"platforms.{platform}")
            if pinned is None:
                errors.append(
                    f"{name}: mise.lock has no {platform} entry, run `mise lock`"
                )
                continue
            algo, _, digest = pinned["checksum"].partition(":")
            if algo != "sha256":
                errors.append(
                    f"{name}/{platform}: checksum {pinned['checksum']!r} is not sha256"
                )
                continue
            rendered = _render_url(body, version, arch)
            if rendered != pinned["url"]:
                errors.append(
                    f"{name}/{platform}: the manifest renders {rendered}, mise.lock "
                    f"downloads {pinned['url']}: fix url_template or arch_alt"
                )
                continue
            shas[arch] = digest
        if len(shas) != len(PLATFORMS):
            continue
        body["version"] = version
        for arch, digest in shas.items():
            body["sha256"][arch] = digest
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check", action="store_true", help="fail if manifest.yaml is stale"
    )
    args = parser.parse_args(argv)

    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.width = 4096
    yaml.indent(mapping=2, sequence=4, offset=2)
    yaml.representer.add_representer(
        type(None), lambda r, _: r.represent_scalar("tag:yaml.org,2002:null", "null")
    )
    before = MANIFEST.read_text(encoding="utf-8")
    manifest = yaml.load(before)
    errors = sync(
        tomllib.loads(MISE_TOML.read_text(encoding="utf-8")),
        tomllib.loads(MISE_LOCK.read_text(encoding="utf-8")),
        manifest,
    )
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    buf = io.StringIO()
    yaml.dump(manifest, buf)
    after = buf.getvalue()
    if after == before:
        print("manifest.yaml matches mise.lock")
        return 0
    if args.check:
        print(
            "manifest.yaml is stale: run `mise run tools-manifest` and commit.",
            file=sys.stderr,
        )
        return 1
    MANIFEST.write_text(after, encoding="utf-8")
    print("manifest.yaml updated from mise.lock")
    return 0


if __name__ == "__main__":
    sys.exit(main())
