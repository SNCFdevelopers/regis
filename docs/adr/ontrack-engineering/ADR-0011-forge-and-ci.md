---
adr: ADR-0011
slug: forge-and-ci
title: Forge and continuous integration
status: accepted
revision: 7
date: 2026-12-12
authors: [Tristan Rivoallan]
supersedes: [local/SDR-0010]
check: npx --no-install ontrack-engineering-check ADR-0011
instructions:
  - "Pin an action to the commit its tag points to, read from the action's repository (`git ls-remote https://github.com/<owner>/<repo> refs/tags/<tag>`, the `^{}` line for an annotated tag), never from memory; when you cannot read it, write no SHA and say which pins are missing."
traits:
  forge:
    vendor: github
    gate: blocking
    audit: zizmor
    integration: up-to-date
---

# Forge and continuous integration

## Status

Accepted

## Context

An agent opening a pull request must know three things. Does a red
pipeline block the merge? Only if a ruleset, on the forge, requires the
check. Does a tool read the workflows it writes? Nobody else does. Is the
default branch tested as merged? Two green pull requests can leave it red
once both merge.

## Decision

An absent `forge.vendor` reads as `github`; `gitlab` means self-managed
Community Edition, and another forge rules `rejected`. `forge.gate: none`
means no pipeline. `queue` and `up-to-date` require `blocking`. Who reviews a change and who merges it is
[ADR-0022](ADR-0022-review-and-merge.md)'s convention: `review.by`.

**Five rules, on either forge, for every job:**

1. Deploy only from the default branch.
2. Deploy secrets live in the forge's protected secrets, never in a file.
3. Pin actions by commit SHA, `actions/*` included, and images by digest,
   never `latest`.
4. No job writes a secret's value to a log.
5. A fork's contribution receives no secret, and no job holding the
   repository's rights runs its code (`pull_request_target`).

An agent names a workflow's secrets; a person sets their values.
Departing from a rule is written in your own ADR, with its reason.

**With `zizmor`:** a job runs `zizmorcore/zizmor-action`, pinned, on every
pull request. A finding is silenced only inline, with its reason
(`# zizmor: ignore[<audit>]`): the agent proposes it, a person merges it.
A `zizmor.yml` does not silence.

**With `queue`:** every workflow behind a required check, or uploading
code scanning results, also runs on `merge_group`. The `merge_queue` rule
takes its method from [ADR-0009](ADR-0009-branching.md)'s
`branching.merge` (`SQUASH`, `MERGE`, `REBASE`), groups `ALLGREEN`, and
keeps GitHub's other defaults. `gh pr merge` queues, so `review.by`
governs it as a merge.

**With `up-to-date`:** the required checks are strict. The agent may
update its own branch, then reports the new result. **With `none`:** a
workflow runs on pushes to the default branch.

**With `gitlab`**, measured on GitLab CE 19.6.2 on 2026-11-30: `blocking`
is "Pipelines must succeed" on and "Skipped pipelines are considered
successful" off; `up-to-date` is a fast-forward or semi-linear merge with
automatic rebase off; `queue` and `zizmor` are not available; deploy
variables are protected.

**Stages follow from other ADRs**; an agent adds no other. With `queue`,
`test`, `scan` and `audit` also run on `merge_group`.

| Stage | Exists when |
| --- | --- |
| `lint`, `test` | a tracked file carries the command |
| `scan` | `vulnerabilities.scanner` is not `none` (ADR-0019) |
| `audit` | `forge.audit` is not `none` |
| `build` | always |
| `image` | `delivery.target: container` (ADR-0012) |
| `release` | `delivery.release_tool` is neither `manual` nor `none` |
| `deploy` | `deployment.manifests` is a relative path; one job per environment |
| propose elsewhere | `deployment.manifests` is a URL |

**Ask before writing, once.** None of the following follows from a trait:
the names of the registry and cluster credentials, the namespace or the
platform's service declaration, the apply tool (ontrack-engineering prescribes
none), who reviews a change proposed elsewhere, and the service URL. **A
deploy job prints** the URL, the deployed commit and, on failure, the
stage that failed and a link to its log.

**Ruling, and where it departs from the recommendation.** Ruled by Tristan Rivoallan on 2026-12-12.
`vendor: github` and `gate: blocking` carry over
[SDR-0010](../local/SDR-0010-forge-and-ci.md), which this ADR supersedes:
`.github/settings.json` requires `lint`, `test`, `security`, `image` and
`pr-title` before a merge on `main`. `audit: zizmor` as recommended; no
workflow runs it yet. `integration: up-to-date` instead of `queue`, although
an organization owns the repository; no reason was given. GitHub offers merge
queues only to public repositories owned by an organization, and regis is
private today.

## Consequences

### Positive

- Nothing merges on red, and the default branch holds what a pipeline ran
  on.

### Negative

- A flaky pipeline blocks everyone.
- zizmor enforces rule 3 and part of rule 5. Rules 1, 2 and 4 stay with
  review.

### Neutral

- The ruleset lives on the forge, outside the repository.

## Alternatives Considered

### `forge.integration: queue`, `up-to-date` or `none`

A queue costs a `merge_group` trigger per required workflow.
`up-to-date` costs about N² runs for N parallel pull requests. `none` is
cheapest, and the default branch can turn red with no pull request at
fault.

### actionlint, or CodeQL's `actions` language

Neither flagged what zizmor found.

## References

- [ADR-0001](ADR-0001-record-architecture-decisions.md): how to rule.
- [Test a workflow](https://github.com/trivoallan/ontrack-engineering/blob/main/docs/how-to/test-a-workflow.md); [what the tools catch](https://github.com/trivoallan/ontrack-engineering/blob/main/docs/evidence/forge-and-ci.md).

**Revisions.** What changed in the convention at each revision, and what
a repository that already ruled must rule on again.

- Revision 2: a new key, `forge.audit` (`zizmor`, another tool or `none`, recommended `zizmor`), three rules for `zizmor`, and an `audit` stage. Rule on `forge.audit`; nothing else to rule on again.
- Revision 3: a new key, `forge.review` (`peer`, `author` or `agent`, recommended `peer`), which says who can accept a change, and what `author` leaves beside each value of `forge.gate`. Rule on `forge.review`; nothing else to rule on again.
- Revision 4: `forge.review` moves to [ADR-0022](ADR-0022-review-and-merge.md) as `review.by`, with what it leaves beside each value of `forge.gate`. Rule on `review.by` there, then delete `forge.review` from this file: the check fails while it remains.
- Revision 5: a new key, `forge.integration` (`queue`, `up-to-date` or `none`; recommended `queue` when an organization owns the repository, `up-to-date` otherwise), and what each value fixes. Rule on `forge.integration`; nothing else to rule on again.
- Revision 6: a new key, `forge.vendor` (`github` or `gitlab`), and what each value of the other keys means on self-managed GitLab CE. An absent key reads as `github`: a repository on GitHub has nothing to rule on. A repository that ruled this ADR `rejected` because its forge is GitLab may rule it again, with `forge.vendor: gitlab`.
- Revision 7: with `forge.gate: blocking`, the check reads the forge's setting: in GitHub Actions, that a ruleset requires at least one status check on the default branch; in GitLab CI with a `GITLAB_TOKEN`, that "Pipelines must succeed" is on. The keys are unchanged: nothing to rule on again. On GitHub, give the ADR-0011 step `GH_TOKEN`; on GitLab, a `GITLAB_TOKEN` variable if you want the setting read. Turn the setting on if the check fails.
