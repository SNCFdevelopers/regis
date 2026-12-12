---
adr: ADR-0011
slug: forge-and-ci
title: Forge and continuous integration
status: proposed
revision: 7
date:
authors: []
supersedes: []
check: npx --no-install ontrack-engineering-check ADR-0011
instructions:
  - "Pin an action to the commit its tag points to, read from the action's repository (`git ls-remote https://github.com/<owner>/<repo> refs/tags/<tag>`, the `^{}` line for an annotated tag), never from memory; when you cannot read it, write no SHA and say which pins are missing."
traits:
  forge:
    vendor:
    gate:
    audit:
    integration:
---

# Forge and continuous integration

## Status

Proposed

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

Everything below disappears when you rule, from this sentence up to the
Consequences heading, which stays. To rule, follow the steps in
[ADR-0001](ADR-0001-record-architecture-decisions.md).

**What ontrack-engineering recommends, and why.**

| Key | Recommended value | Reason |
| --- | --- | --- |
| `forge.vendor` | the forge the repository is on | an agent on GitLab that reads `gh` and rulesets here looks for settings that do not exist |
| `forge.gate` | `blocking` | a check that prevents nothing is a report. Make it real with a ruleset that requires the pipeline's checks on the default branch |
| `forge.audit` | `zizmor` | it reads workflows for a movable reference, `pull_request_target`, a template expanded into `run:`, and permissions wider than a job needs. actionlint checks that a workflow parses, not that it is safe |
| `forge.integration` | `queue` when an organization owns the repository, `up-to-date` otherwise | either makes the default branch hold exactly what a pipeline ran on. GitHub offers merge queues only to public repositories owned by an organization, and to private ones on GitHub Enterprise Cloud |

**The `check:` line stays.** Once this ADR is `accepted`, `ontrack check`
runs it from your repository's root. It reads the keys you ruled:

- `forge.vendor`: absent reads as `github`. An empty key, or a value other
  than `github` and `gitlab`, fails. **With `gitlab`**, the lines below change:
  - `forge.gate: blocking` or `informative` asks for a committed
    `.gitlab-ci.yml` at the root. With `blocking`, in GitLab CI, it also
    reads that "Pipelines must succeed" is on, with the `GITLAB_TOKEN`
    variable [ADR-0009](ADR-0009-branching.md) describes (a project access
    token with `read_api`). Without it, or outside GitLab CI, the setting is
    not read;
  - `forge.audit: zizmor` and `forge.integration: queue` fail;
  - `up-to-date` and `none` say that the merge settings and the triggers are
    not read. `up-to-date` still requires `forge.gate: blocking`;
  - no other setting of GitLab is read: the job's token does not give access
    to the protected branches.
- `forge.gate`: with `blocking` or `informative`, at least one workflow in
  `.github/workflows/`. With `blocking`, **in GitHub Actions only**, it also
  reads the default branch's rules through `gh api`, as ADR-0022's check
  does, and fails unless a ruleset requires at least one status check: that
  setting changes in the forge's interface, with no pull request. Give the
  step the job's token (`GH_TOKEN: ${{ github.token }}`); read access is
  enough. Outside GitHub Actions, it says it did not read the ruleset.
- `forge.audit`: with `zizmor`, it runs `zizmor --offline --no-config` on
  the committed workflows and fails on any finding no inline ignore covers.
  This one reads what the workflows say. It loads no configuration, so a
  `zizmor.yml` in your repository does not change its result. It takes
  zizmor from mise when [ADR-0025](ADR-0025-tools.md) rules
  `tools.manager: mise`, from the `PATH` otherwise, never from
  `node_modules/.bin`, and prints the version it ran. The online audits run
  only in CI.
- `forge.integration`: empty fails. `queue` or `up-to-date` without
  `forge.gate: blocking` fails.
  - With `queue`, at least one committed workflow runs on `merge_group`,
    and so does every workflow that uses `github/codeql-action/analyze`
    or `upload-sarif`.
  - With `none` and a pipeline, at least one workflow runs on pushes to
    the default branch.
  - **In GitHub Actions only**, it reads the default branch's rules
    through `gh api`, as ADR-0022's check does. With `queue`, it reads the `merge_queue`
    rule's merge method against `branching.merge` and its grouping. It
    also checks that every required status check named after a committed
    job comes from a workflow that runs on `merge_group`. With
    `up-to-date`, it reads that the required status checks are strict.
    Outside GitHub Actions, it says it did not read the ruleset.
  - It reads the triggers line by line, without a YAML parser. A
    `merge_group` written in a form it does not read counts as absent,
    and the message names the file.
- `forge.review`, left from revision 3: the check fails and names
  ADR-0022's `review.by`, where the key moved.

Any other value has nothing to check, and passes.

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
