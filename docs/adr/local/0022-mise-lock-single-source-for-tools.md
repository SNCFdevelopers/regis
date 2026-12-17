---
adr: "0022"
slug: mise-lock-single-source-for-tools
title: mise.lock is the single source of the tools regis runs, and Renovate moves it
status: accepted
date: 2026-12-17
authors: [Tristan Rivoallan]
supersedes: []
---

# mise.lock is the single source of the tools regis runs, and Renovate moves it

## Status

Accepted

## Context

regis pinned its external tools in two places. `mise.toml` and `mise.lock`
([ADR-0025](../ontrack-engineering/ADR-0025-tools.md)) held the tools of the
CI and the workstation. `regis/adapters/driven/tools/manifest.yaml` held the
tools the image ships and the lazy fetcher downloads, maintained by hand with
a script. The two drifted: the CI scanned with grype 0.122.1, the image
shipped grype 0.112.0.

Dependabot ([ADR-0018](../ontrack-engineering/ADR-0018-dependencies.md)) has
no mise ecosystem, so neither file moved unless a person moved it.

## Decision

We will declare every tool regis runs in `mise.toml`, with the `github`
backend and an asset pattern per Linux platform, and keep their checksums in
`mise.lock`.

- `mise run tools-manifest` copies each tool's version and its linux-x64 and
  linux-arm64 checksums from `mise.lock` into `manifest.yaml`. It checks that
  the manifest's URL template renders the URL the lock downloads.
- `manifest.yaml` keeps what mise does not know: archive layout, member,
  cosign policy. Its `sha256` now pins the downloaded asset, as `mise.lock`
  does, not the extracted binary.
- `mise run lint` fails while `manifest.yaml` is behind `mise.lock`.
- Renovate updates `mise.toml` and refreshes `mise.lock` (`mise` manager
  only). The `tools-manifest-sync` workflow then commits the manifest to its
  pull request. Dependabot keeps every other package manager.
- ADR-0018's rules hold: a 7-day minimum release age, and only patches
  merged without a person.

## Consequences

### Positive

- One version per tool: what the CI scans with is what the image ships.
- Tool updates arrive as pull requests, with their checksums.

### Negative

- Renovate runs next to Dependabot, from a workflow with the CI app's token.
- A workstation that runs `mise install` also fetches syft and grype for
  macOS; the Linux-only tools are kept off it with `os = ["linux"]`.

## Alternatives Considered

- **Install the tools with mise inside the image.** Rejected: the lazy
  fetcher would still need its own manifest, so two sources would remain.
- **Call mise at runtime.** Rejected: every user of the PyPI package would
  need mise.
- **Bump the pins by hand.** Rejected: that is how syft and grype drifted.

## References

- Issue #970
- [ADR-0025 Tools outside the package manager](../ontrack-engineering/ADR-0025-tools.md)
- [ADR-0018 Dependencies](../ontrack-engineering/ADR-0018-dependencies.md)
- [Renovate's mise manager](https://docs.renovatebot.com/modules/manager/mise/)
