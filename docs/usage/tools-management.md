# Managing Analyzer Tools

The default `regis:latest` image is **slim** — only the regis CLI and `regctl` are baked in. Scanner binaries (`grype`, `syft`, `trufflehog`, `hadolint`, `dockle`, `cosign`) are downloaded on first use to a local cache, verified against pinned sha256s (and cosign signatures when available).

## When are tools fetched?

- **Lazy** (default): the first analyzer that needs a tool downloads it, verifies its sha256 (and cosign signature when the manifest declares one), and caches it under `$XDG_CACHE_HOME/regis/tools/`.
- **Explicit pre-warm**: run `regis bootstrap tools` (recommended in CI for clean logs and predictable timing).
- **Status check**: `regis bootstrap tools --check` or `regis doctor`.

Whenever Regis fetches a tool — lazily during `regis analyze` or eagerly via `regis bootstrap tools` — it prints a one-line progress notice to stderr:

```text
⬇ Fetching grype 0.74.7 (linux-arm64)…
✓ Fetched grype (12.4 MB in 1.3s)
```

Pass the global `--quiet` flag to suppress these notices.

## Cache location

Resolved in order:

1. `$REGIS_CACHE_DIR` (explicit override)
2. `$XDG_CACHE_HOME/regis/tools/`
3. `~/.cache/regis/tools/`

Layout: `<cache>/<tool>/<version>/linux-<arch>/<tool>`.

## Air-gapped environments

Two options:

1. **Pull the full image** — `ghcr.io/sncfdevelopers/regis:latest-full` bakes all scanners in (≈ 484 MB). Use this when the build environment cannot reach `github.com/releases`.
2. **Configure a local mirror** — set `REGIS_TOOLS_MIRROR` to a base URL serving `<mirror>/<tool>/<version>/<tool>_<version>_linux_<arch>{ext}`. The lazy fetcher consults the mirror instead of GitHub.

## Environment variables

| Variable               | Effect                                                   |
| :--------------------- | :------------------------------------------------------- |
| `REGIS_CACHE_DIR`      | Override cache root.                                     |
| `REGIS_TOOLS_MIRROR`   | Base URL alternative to GitHub releases.                 |
| `REGIS_OFFLINE`        | `1` → never fetch over the network; cache-only.          |
| `REGIS_REQUIRE_COSIGN` | `1` → fail when cosign verification cannot be performed. |

## Signature verification

When the `cosign` binary is on `$PATH` and the manifest declares an issuer/identity for a tool, regis runs `cosign verify-blob` against the signature published next to the release URL. Best-effort by default — install cosign and set `REGIS_REQUIRE_COSIGN=1` to enforce.

## CI cache examples

### GitHub Actions

```yaml
- uses: actions/cache@v4
  with:
    path: ~/.cache/regis/tools
    key: regis-tools-${{ hashFiles('regis/adapters/driven/tools/manifest.yaml') }}
- run: |
    docker run -v "$HOME/.cache/regis:/home/regis/.cache/regis" \
      ghcr.io/sncfdevelopers/regis:latest analyze $IMAGE
```

### GitLab CI

```yaml
cache:
  key:
    files: [regis/adapters/driven/tools/manifest.yaml]
  paths: [.regis-cache/]
script:
  - docker run -v "$PWD/.regis-cache:/home/regis/.cache/regis" \
    ghcr.io/sncfdevelopers/regis:latest analyze $IMAGE
```

## Image variants

| Tag                             | Base               | Size     | Use case                                |
| :------------------------------ | :----------------- | :------- | :-------------------------------------- |
| `:latest`, `:VERSION`           | python:3.11-alpine | ≈ 156 MB | Default — networked CI, dev             |
| `:latest-full`, `:VERSION-full` | python:3.11-alpine | ≈ 484 MB | Air-gapped or rate-limited environments |

Both run as `regis:1001`. To debug the slim image, use Alpine's bundled BusyBox shell:

```bash
docker run --rm -it --entrypoint /bin/sh ghcr.io/sncfdevelopers/regis:latest
```

## For maintainers

### Updating tool pins

Tool versions and sha256s live in `regis/adapters/driven/tools/manifest.yaml`. The `Dockerfile` reads the same file: its `tools-fetcher` stage downloads each binary from the manifest's URL and fails the build unless the binary's sha256 matches the pin (`sha256sum -c`), so bumping the manifest also bumps both image variants. Renovate does not auto-update this file out of the box (per-arch sha256 pins need a bespoke custom manager, not yet configured). The bump workflow is manual:

1. Edit `regis/adapters/driven/tools/manifest.yaml`, bump the `version:` field for the tool.
2. Recompute its sha256 for amd64 and arm64. Either re-run `scripts/compute_tool_hashes.sh` for the full set, or manually:

   ```bash
   curl -sSfL "<URL with new version>" | sha256sum
   ```

3. Update the `sha256.amd64` and `sha256.arm64` fields with the new values.
4. Open a PR. The `CI / Tools Manifest` workflow re-verifies every sha256 against the live URL — it will fail if you miscopied a digest, mistyped a version, or the release was retracted.

The same workflow runs weekly on a cron to detect upstream drift (a release republished with different bytes, a 301 to a renamed asset, etc.).
