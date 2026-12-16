---
adr: "0021"
slug: merge-queue
title: Merge through a merge queue
status: accepted
date: 2026-12-16
authors: [Tristan Rivoallan]
supersedes: [ontrack-engineering/ADR-0011]
instructions:
  - "Pin an action to the commit its tag points to, read from the action's repository (`git ls-remote https://github.com/<owner>/<repo> refs/tags/<tag>`, the `^{}` line for an annotated tag), never from memory; when you cannot read it, write no SHA and say which pins are missing."
traits:
  forge:
    vendor: github
    gate: blocking
    audit: zizmor
    integration: queue
---

# Merge through a merge queue

## Status

Accepted

## Context

[ADR-0011](../ontrack-engineering/ADR-0011-forge-and-ci.md) ruled
`forge.integration: up-to-date`, so that the default branch is tested as
merged. The `main` ruleset never matched it: its required checks are not
strict (`strict_required_status_checks_policy: false` in
`.github/settings.json`), so two green pull requests can still leave `main`
red once both merge.

`regis` is now a public repository of the `SNCFdevelopers` organization,
where GitHub offers merge queues. A queue tests each pull request on top of
`main` and of the pull requests queued before it, without asking anyone to
update a branch by hand.

## Decision

We will merge through a merge queue. This ADR keeps every trait of
ADR-0011 and changes one: `forge.integration` is `queue`.

- The `main` ruleset carries a `merge_queue` rule: method `SQUASH`
  (ADR-0009's `branching.merge`), grouping `ALLGREEN`, GitHub's other
  defaults (build 5, merge 1 to 5, wait 5 minutes, check timeout 60 minutes).
- Every workflow behind a required check also runs on `merge_group`.
  `pr-title` reports success there without checking: the title was checked
  on the pull request.
- `gh pr merge` queues the pull request; ADR-0022's `review.by` governs it
  as a merge.

## Consequences

### Positive

- `main` is tested as merged, which ADR-0011 wanted and the ruleset never
  enforced.
- Nobody rebases a green pull request just because `main` moved.

### Negative

- Each merge runs the required workflows once more, on the queue's branch.
- A merge takes as long as the slowest required check.

### Neutral

- CodeQL merge protection does not apply to merge queue groups: it keeps
  blocking on the pull request only.
- Administrators keep their ruleset bypass.

## Alternatives Considered

- **Keep `up-to-date` and make the checks strict.** Rejected: about N² runs
  for N parallel pull requests, and each author updates their branch by hand.
- **Keep `up-to-date` as written.** Rejected: the ruling is not enforced.

## References

- [ADR-0011 Forge and continuous integration](../ontrack-engineering/ADR-0011-forge-and-ci.md)
- [ADR-0009 Branching](../ontrack-engineering/ADR-0009-branching.md)
- [GitHub: managing a merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)
