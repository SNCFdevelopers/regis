---
adr: "0022"
slug: codeql-default-setup
title: Run CodeQL through GitHub's default setup
status: accepted
date: 2026-12-16
authors: [Tristan Rivoallan]
supersedes: [ontrack-engineering/ADR-0024]
instructions:
  - "Never turn a failing code scan green by silencing it: no dismissed alert, no excluded path, no removed query or rule, no lower security-alerts threshold. Fix the code, tests included. When the finding is a false positive, propose the exclusion with its reason, in a pull request of its own, and leave it to a person to dismiss or merge."
traits:
  code_scanning:
    tool: codeql
    fail_on: high
---

# Run CodeQL through GitHub's default setup

## Status

Accepted

## Context

[ADR-0024](../ontrack-engineering/ADR-0024-code-scanning.md) rules
`code_scanning.tool: codeql` and shows it as a `codeql.yml` workflow
(advanced setup). Its check looks for `github/codeql-action/analyze` in a
workflow.

The `SNCFdevelopers` organization applies the code security configuration
`baseline-gouvernance-public` to its public repositories. It turns on
CodeQL's default setup, which analyses `actions` and `python` on pull
requests, on `main` and on a weekly schedule. GitHub refuses advanced-setup
uploads while default setup is on, so both cannot run. The maintainer chose
default setup for `uske` on 2026-12-16; `regis` follows.

## Decision

We will run CodeQL through the organization's default setup, with no
`codeql.yml` workflow. This ADR keeps every trait of ADR-0024:
`code_scanning.tool` is `codeql`, `code_scanning.fail_on` is `high`.

- The `main` ruleset requires CodeQL's results with a security-alerts
  threshold of `high_or_higher` (`.github/settings.json`).
- ADR-0024's rule against silencing a scan applies unchanged.

## Consequences

### Positive

- The organization keeps one CodeQL configuration for all its public
  repositories, languages and schedule included.
- No workflow or action pin to maintain.

### Negative

- `ontrack check` no longer runs ADR-0024's check, which this ADR
  supersedes. The `settings` workflow keeps default setup on instead
  (`code_scanning_default_setup` in `.github/settings.json`).
- Default setup cannot pin the CodeQL version or add query packs.

### Neutral

- Alerts on code that default setup no longer analyses (the JavaScript of
  the removed `docs/website`) stay open until a person closes them.

## Alternatives Considered

- **A `codeql.yml` workflow, as ADR-0024 shows.** Rejected: the organization
  configuration turns default setup on, and GitHub refuses both together.

## References

- [ADR-0024 Code scanning](../ontrack-engineering/ADR-0024-code-scanning.md)
- [Local ADR 0021 Merge through a merge queue](0021-merge-queue.md)
