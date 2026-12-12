---
adr: ADR-0013
slug: frontend
title: Frontend
status: rejected
revision: 1
date: 2026-10-17
authors: [Tristan Rivoallan]
supersedes: [local/SDR-0013]
---

# Frontend

## Status

Rejected

## Context

While this key is empty, an agent writing a user interface picks its own
framework, and picks a different one on the next repository. Once it is
written, the agent sets up that framework without deliberating, and follows
the rules below.

**What this ADR does not decide:** the test runner and its command, which
are read from the repository's own files, and the coverage threshold, which
is [ADR-0007](ADR-0007-tests.md)'s. A repository with no user interface (a
service, a library, a command-line tool) rules this ADR `rejected`.

## Decision

**What ontrack-engineering recommends, and why.**

| Key | Recommended value | Reason |
| --- | --- | --- |
| `frontend.framework` | `astro` | the same Vite toolchain as the documentation site ([ADR-0008](ADR-0008-documentation.md)), static HTML by default so a page ships no JavaScript it does not need, and islands in React, Vue or Svelte where a page needs interactivity |

**The value is the name the framework is installed under** (`astro`,
`react`, `vue`, `svelte`, `@angular/core`…), with no version: the version
lives in the dependency file. Any framework is a valid value; another one
than `astro` says why in this ADR's body.

**What ontrack-engineering fixes, whatever the framework.**

1. **Pin the scaffolder and the major version.** Create the project with an
   exact version of its generator (`npm create astro@<version>`), never
   `@latest`, never a globally installed command line. No version range in
   the dependency file crosses a major version.
2. **One package manager, one lockfile.** A second package manager adds a
   second lockfile, and the two drift.
3. **Pin coupled packages exactly.** Packages that must move together (a
   component library and its framework bindings) use the same exact
   version, without `^` or `~`.
4. **Commit no unpinned tool configuration a generator leaves behind.** An
   `.mcp.json` that runs `npx -y <package>` resolves a different server on
   every run: delete it before the first commit, or pin it.
5. **Style through design tokens.** No hard-coded colour, font weight or
   spacing in components: they come from the design system's tokens or
   theme, so a change of theme is one change.
6. **Self-host fonts.** A font loaded from a third-party host leaks visits,
   needs a `font-src` entry in the Content Security Policy, and cannot be
   pinned, since `@font-face` takes no integrity attribute. Fetch font and
   icon files at a tag, never a branch, and check them against their
   published hashes.
7. **Test end to end with Playwright.** Wait for the state you assert
   instead of reading it immediately, and check which element actually
   scrolls before scrolling.
8. **Write down silent failures.** A setup step whose omission renders a
   blank page with no error (an unregistered component, a missing theme
   class) is listed in the repository's own documentation.

**Departing from a rule** is declared in your own ADR, with its reason.

**Ruling: rejected.** Carried over from [SDR-0013](../local/SDR-0013-frontend.md),
ruled on 2026-10-17: `regis` has no frontend application. **What stands in for
it**: the HTML report templates, under the commit scope `templates`, and the
*Google HTML/CSS Style Guide* named in `CLAUDE.md`.

## Consequences

### Positive

- No framework, scaffolder or design system to maintain for a repository
  whose only HTML is a generated report.

### Negative

- The rules above (pinned scaffolder, design tokens, self-hosted fonts,
  Playwright) do not apply to the report templates; review alone keeps them
  tidy.

### Neutral

- If `regis` ever ships a user interface, this ruling is reopened with a new
  ADR.

## Alternatives Considered

### `astro`

Static by default, islands for interactivity, Vite underneath. Recommended.

### `react`

The most widely used, and the one coding agents write most reliably. A
better fit than Astro for an application that is interactive throughout.

### `vue` or `svelte`

Single-file components and a smaller runtime than React; less common, so
fewer ready-made libraries.

### `@angular/core`

A complete framework with strong conventions, and a major version to track
twice a year.

## References

- Suggested skills: `frontend-design` from `frontend-design@claude-plugins-official`; `playwright` from `playwright@melodic-software` (rule 7); `accessibility-review` from `design@knowledge-work-plugins`.
- [ADR-0001](ADR-0001-record-architecture-decisions.md): how ontrack-engineering ADRs are ruled on.
- [Astro](https://astro.build/) and [Playwright](https://playwright.dev/).

**The key.**

| Key | What it holds | Allowed values |
| --- | --- | --- |
| `frontend.framework` | the frontend framework, as installed | a package name such as `astro`, `react`, `vue`, `svelte` or `@angular/core` |

**Not checked against a list**: frameworks are not a closed set. The schema
checks that you gave a value, never that the value is right.

**An empty key is not a value**: this one is required. The value is
written in this file and nowhere else; whoever needs it links here. See
ADR-0001 for the check command.
