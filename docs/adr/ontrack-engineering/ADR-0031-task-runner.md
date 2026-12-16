---
adr: ADR-0031
slug: task-runner
title: Task runner
summary: >-
  One task runner is the entry point for a repository's commands, with five
  task names every repository answers: setup, test, lint, build, check.
  Recommended: mise tasks, delegating to the package scripts.
status: proposed
revision: 1
date:
authors: []
supersedes: []
check: npx --no-install ontrack-engineering-check ADR-0031
instructions:
  - "Run a repository's commands through the `tasks.runner` tasks `setup`, `test`, `lint` and `build`, and run `check` before pushing. Call a tool directly only where no task covers it."
  - "A new command that people, the CI or an agent run more than once becomes a task that calls the package script or the tool. A workflow step calls that task and never copies its command."
traits:
  tasks:
    runner:
---

# Task runner

## Status

Proposed

## Context

Nothing tells an agent which command tests, lints or builds a repository.
It guesses from the manifest, a `Makefile`, the README or the workflows.

The workstation, the CI, the hook and an agent session can also run
different commands for the same job. A workflow may run `npm test`, then
inline check commands that nobody runs before pushing. The CI then fails
on something the contributor never ran.

[ADR-0025, tools](ADR-0025-tools.md) already pins the tools in one place.
It says nothing about the commands that call them.

## Decision

**What ontrack-engineering fixes, whatever you rule:**

1. **Five task names, in every repository.** The runner answers each of
   them. A repository adds its own tasks freely.

   | Task | What it does |
   | --- | --- |
   | `setup` | what a fresh checkout needs: the pinned tools, then the dependencies |
   | `test` | the tests |
   | `lint` | the linters and formatters, in check mode |
   | `build` | the artifact a release ships |
   | `check` | every step the pull request gate blocks on that runs outside CI, `ontrack check` included. The one command before pushing |

2. **A task with nothing to do stays, as a no-op.** Its description says
   why, for example "documentation only, nothing to build". An agent reads
   "nothing to do" instead of searching.
3. **A task delegates; it does not copy.** It calls the package script or
   the tool. Each command keeps one definition, and `npm test` stays valid
   for people and ecosystem tools.
4. **The CI calls the tasks.** A workflow step that tests, lints or builds
   runs the task. Steps only the CI runs stay inline: publish, upload,
   calls to the forge.

**What ontrack-engineering recommends, and why.**

| Key | Recommended value | Reason |
| --- | --- | --- |
| `tasks.runner` | `mise` | ADR-0025 already recommends mise and installs it pinned everywhere, so the runner costs no new binary. It works for any language |

Everything below disappears when you rule, from this sentence up to the
Consequences heading, which stays. To rule, follow the steps in
[ADR-0001, ADRs](ADR-0001-record-architecture-decisions.md).

**The `check:` line stays.** Once this ADR is `accepted`, `ontrack check`
lists the repository's tasks and fails when one of the five is missing:

- with `mise`, from `mise tasks`. A task with no description fails too;
- with `just`, from `just --summary`. Without just, the check exits 78,
  "not checked";
- with `make`, from the targets of the committed `Makefile`;
- with `scripts`, from the `scripts` of `package.json`. Without one, the
  check exits 78;
- with `none`, nothing is listed.

## Consequences

### Positive

- An agent finds how to test, lint and build a repository in any
  language, without guessing.
- A contributor runs before pushing what the CI blocks on.
- Each command has one definition, for the workstation, the CI and the
  agent.

### Negative

- One more file to read before a command: the runner's, then the script
  it calls.
- A workflow step reads `mise run test` where it read `npm test`.

### Neutral

- The check reads which tasks exist, not what they run. Review covers
  the inline commands left in workflows.

## Alternatives Considered

### A revision of ADR-0025

Pinned tools and repository commands are two questions. A revision would
make every repository rule ADR-0025 again.

### `just` or `make`

Both are task runners that agents know. `just` is one more binary to pin
under ADR-0025. `make` is installed almost everywhere, but its syntax
treats tabs and file targets in ways a task list does not need.

### The package manager's scripts (`scripts`)

No new file. But each ecosystem has its own, or none: Python's
`pyproject.toml` has no standard task table.

### Moving the commands into the runner

One file for every command. It breaks `npm test` for people and tools,
and a migration costs more than a line per task.

### A task for the pre-commit hook

The hook of [ADR-0015, secrets](ADR-0015-secrets.md) runs the pinned
guard with `mise which`, and fails closed without it. A task would add a
step between the hook and the binary, and nothing else.

### No fixed names

Each repository picks its own. Then an agent must read every runner file
to learn them, the problem this ADR was written to end.

## References

- Original to ontrack-engineering.
- [ADR-0001, ADRs](ADR-0001-record-architecture-decisions.md): how ADRs are ruled on.
- [ADR-0025, tools](ADR-0025-tools.md): the pinned tools the tasks call.
- [ADR-0011, forge and CI](ADR-0011-forge-and-ci.md): the pull request gate `check` mirrors.
- mise: [tasks](https://mise.jdx.dev/tasks/), [`mise tasks ls`](https://mise.jdx.dev/cli/tasks/ls.html).
- just: [`--summary`](https://just.systems/man/en/listing-available-recipes.html).
- Read on 2026-12-12.

**The key.**

| Key | What it holds | Allowed values |
| --- | --- | --- |
| `tasks.runner` | the runner a repository's commands go through | `mise`, `just`, `make`, `scripts`, `none` |

**`rejected` means the repository's commands have no common entry point.**
An empty key is not a value. The value is written in this file and
nowhere else; whoever needs it links here. See ADR-0001 for the check
command.
