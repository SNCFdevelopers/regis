# Architecture Decisions

Decisions live in [`docs/adr/`](../../adr/), one file each, in ADR-0001's format. This page is their index; it does not repeat them. An ADR is in force when it is `accepted` and no other lists it under `supersedes:`.

## Conventions: `docs/adr/ontrack-engineering/`

ADR-0001 to ADR-0028, imported from the ontrack-engineering track and ruled for regis on 2026-12-12. AGENTS.md summarises what each rules, in its ontrack block. Each supersedes the `SDR-*` it replaces.

## regis's own decisions: `docs/adr/local/`

| ADR | Decision | Status | Quality goals |
| --- | --- | --- | --- |
| [0015](../../adr/local/0015-analyzers-discovered-through-entry-points.md) | Analyzers are discovered through Python entry points | in force | 4 |
| [0016](../../adr/local/0016-rules-in-json-logic.md) | Rules are JSON Logic, with custom operators | superseded by 0024 | 1, 2 |
| [0017](../../adr/local/0017-parallel-analysis-one-client-per-thread.md) | Analyzers run in a thread pool, one registry client per thread | in force | 3 |
| [0018](../../adr/local/0018-external-tools-as-subprocesses.md) | External tools are called as subprocesses, versions pinned | in force | 1 |
| [0020](../../adr/local/0020-drop-the-shared-ci-socle.md) | No CI socle shared with `knock` and `uske`: `regis` owns its `.github/` | in force | 3 |
| [0022](../../adr/local/0022-mise-lock-single-source-for-tools.md) | `mise.lock` is the single source of the tools regis runs; Renovate moves it | in force | 1 |
| [0024](../../adr/local/0024-conditions-in-cel.md) | Playbook conditions are written in CEL, missing data stays incomplete | in force | 1, 2 |
| SDR-0001 to SDR-0011 | The first rulings on the conventions | superseded by ADR-0001 to ADR-0012 | |
| SDR-0000, SDR-0013, SDR-0014 | No service principles, no frontend framework, no Jira | rejected (0013 and 0014 also superseded) | |

## Earlier decisions, before ADRs

Kept from the former decision log; each would be a new local ADR if reopened.

- **2026-06, hexagonal migration.** The core moved to ports and adapters in phases P0 to P5. `analyze(ctx)` replaced `analyze(client, repo, tag, platform)` (breaking for third-party analyzers); `AnalyzerProvider` lives in `core/ports` because ports cannot import the domain. Spec: `docs/superpowers/specs/2026-06-13-hexagonal-architecture-design.md`.
- **2026-06-05, four-layer vocabulary** (PR #646): see [section 8](08-cross-cutting-concepts.md#vocabulary).
- **2026-06-04, the GitHub Action leaves the core** for `regis-action`, with its own versions.
- **2026-06-01, playbooks take the Kubernetes envelope** (`apiVersion`, `kind`, `metadata`, `spec`; PR #640). The report's integer `schemaVersion` is a different thing and stays.
- **2026-06-01, the dashboard leaves the core** for `regis-dashboard`; the two meet only through the report and its `schemaVersion`, checked dashboard-side.
- **2026-05, tool output shapes locked** for grype, syft, trufflehog and regctl, with fixtures under `tests/fixtures/`. Notable: grype's unknown `fix.state` is `""`; syft's `metadata.tools` is an object; grype and syft share `SYFT_REGISTRY_AUTH_*`; trufflehog exits 0 when it finds secrets; regctl indexes hold attestation entries (`platform.os: unknown`) to filter.
