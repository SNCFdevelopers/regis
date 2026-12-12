---
adr: "0020"
slug: drop-the-shared-ci-socle
title: Drop the shared CI socle
status: accepted
date: 2026-12-12
authors: [Tristan Rivoallan]
supersedes: []
---

# Drop the shared CI socle

## Status

Accepted

## Context

`regis`, `knock` and `uske` kept a common CI socle: the `ci`, `pr-title`, `release`, `renovate`
and `settings` workflows, `.github/renovate.json5`, `.github/apply-settings.sh`,
`.github/pip-audit-gate.py`, `LICENSE`, `SECURITY.md`, `CODE_OF_CONDUCT.md` and a README block
were byte-identical in the three repositories. A change was made in `regis`, then copied, and the
weekly `socle-drift` workflow reported any difference.

The three repositories now follow the ontrack-engineering ADRs (`docs/adr/ontrack-engineering/`).
These ADRs carry the rules the socle was meant to keep in step: commit format, forge and CI,
delivery, dependencies, vulnerabilities. Keeping the files byte-identical on top of them adds a
second mechanism for the same goal, and it blocks any change that suits one repository only.

## Decision

We will drop the shared CI socle. `socle-drift` is removed, and so is the requirement that these
files stay byte-identical. Each repository owns its `.github/` files, its `LICENSE`, its
`SECURITY.md`, its `CODE_OF_CONDUCT.md` and its README. The rules shared with the other two
repositories come from the ontrack-engineering ADRs.

## Consequences

### Positive

- A repository changes its CI without first changing `regis` and copying the change.
- Python files under `.github/` are linted by the repository that holds them.

### Negative

- The files may diverge between the three repositories. Nothing reports it.
- A change wanted in all three repositories is made three times, one pull request each.

### Neutral

- The files stay in place, with their current content. Only the requirement and the drift check
  go.
- Workflows still named `extra-*.yml` keep their name.

## Alternatives Considered

- **Keep the socle next to ontrack-engineering.** Rejected: two mechanisms for one goal, and the
  socle overrides the per-repository rulings that ontrack-engineering asks for.
- **Move the shared files into a reusable workflow or a template repository.** Rejected: it keeps
  the coupling the ontrack-engineering ADRs make unnecessary.

## References

- [ADR-0011 Forge and continuous integration](../ontrack-engineering/ADR-0011-forge-and-ci.md)
