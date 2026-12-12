---
adr: "0019"
title: mise tasks as the task runner
status: proposed
date: 2026-12-12
authors: [Tristan Rivoallan]
supersedes: []
---

# mise tasks as the task runner

## Context and Problem Statement

The CI and the contributors ran the repository's commands through a `Makefile`: `lint`, `test`, `security`, `audit`, `hooks`, `image`, `smoke`, `reference` and `settings`. Since `mise.toml` pins `gitleaks` and `zizmor` (ADR-0025), every contributor already needs `mise`, and two tools described the same workflow: `make` ran the commands, `mise` provided some of the binaries they call.

## Considered Options

* Keep the `Makefile`, and call `mise exec` from its targets.
* Move the targets to tasks in `mise.toml`.
* Move the targets to a third runner, such as `just` or `task`.

## Decision Outcome

Move the targets to tasks in `mise.toml`, under the same names, and delete the `Makefile`. The CI calls only `mise run <task>`; `mise tasks` lists them.

The `Makefile` was rejected because it kept two tools for one job, and because its recipes need `$$` escaping and `$(MAKE)` recursion that a shell script does not. A third runner was rejected because it would add a tool where `mise` is already required.

### Consequences

One tool installs the pinned binaries and runs the commands, locally and in CI; a task runs with its tools on the `PATH`, without `mise exec`.
`ci-tools` disappears: a tool the CI needs is declared in `[tools]` and installed by `jdx/mise-action`.
`smoke` reads its image from `CI_IMAGE` instead of a `make` variable: `CI_IMAGE=<ref> mise run smoke`.
The cost: `ci.yml` and `release.yml` are socle files, identical in `regis`, `knock` and `uske`. `socle-drift` reports them until `knock` and `uske` move to mise tasks too.
