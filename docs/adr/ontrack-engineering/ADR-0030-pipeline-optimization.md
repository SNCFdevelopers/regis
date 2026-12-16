---
adr: ADR-0030
slug: pipeline-optimization
title: Pipeline optimization
summary: >-
  An agent speeds up CI by skipping jobs, never the pipeline a merge waits
  for, and caches only in untrusted jobs. Every job has a timeout, and a
  new push cancels the superseded run.
status: proposed
revision: 1
date:
authors: []
supersedes: []
check: npx --no-install ontrack-engineering-check ADR-0030
instructions:
  - "Never filter on changed paths the pipeline a merge waits for, nor a scan. Skip jobs instead, and read the forge's required checks before narrowing anything."
  - "Before adding a cache, read the job's permissions and secrets. Never cache in a job that publishes, deploys, signs, reads a secret or holds a write permission."
  - "Give every job a timeout within `pipeline.timeout`. Let a new push cancel the superseded run of a change, never a run on the default branch or a release."
traits:
  pipeline:
    timeout:
    cache:
---

# Pipeline optimization

## Status

Proposed

## Context

An agent asked to make CI faster reaches for two tools. On any forge, each
can break the repository:

- **A filter on changed paths.** A change outside the paths starts no
  pipeline. If a merge waits for that pipeline, the change waits forever.
- **A cache in the wrong job.** Restored in a job that publishes, it lets
  an earlier, less trusted run write the release: cache poisoning.

## Decision

**What ontrack-engineering fixes, whatever you rule:**

1. **Skip jobs, never the pipeline a merge waits for.** A job may skip
   when its files did not change. Scans are never narrowed:
   [ADR-0019, vulnerabilities](ADR-0019-vulnerabilities.md),
   [ADR-0024, code scanning](ADR-0024-code-scanning.md) and the audit of
   [ADR-0011, forge and CI](ADR-0011-forge-and-ci.md).
2. **Cache by trust.** A job with no secret and no write permission may
   cache. A job that publishes, deploys, signs, reads a secret or holds a
   write permission never does.
3. **Every job has a timeout**, shorter than the forge's default.
4. **A new push cancels the superseded run** of the same change. A run on
   the default branch or a release is never cancelled.

**On each forge**, as ADR-0011, forge and CI, rules `forge.vendor`:

| Rule | GitHub Actions | GitLab CI |
| --- | --- | --- |
| 1. skip jobs | no `paths:` on a workflow behind a required check or on `merge_group`; a job skips with `if:` | no `changes:` under `workflow: rules`; a job skips with `rules: changes:` |
| 2. trusted job | a write permission, a secret, an `environment:`, no `permissions:` | an `environment:`, `release:`, `id_tokens:` or `secrets:` |
| 3. timeout | `timeout-minutes` | `timeout:`, on the job or under `default:` |
| 4. cancel | a `concurrency` group per pull request, cancelling pull request runs only | `interruptible: true`, except deploys; no `auto_cancel` on the default branch |

How to write each, with examples:
[optimize a pipeline](https://github.com/trivoallan/ontrack-engineering/blob/main/docs/how-to/optimize-a-pipeline.md).

**What ontrack-engineering recommends, and why.**

| Key | Recommended value | Reason |
| --- | --- | --- |
| `pipeline.timeout` | `30` | runs take minutes; thirty stops a hang long before the forge does |
| `pipeline.cache` | `untrusted-only` | a cache saves minutes where nothing trusted runs |

Everything below disappears when you rule, from this sentence up to the
Consequences heading, which stays. To rule, follow the steps in
[ADR-0001, ADRs](ADR-0001-record-architecture-decisions.md).

**The `check:` line stays.** Once this ADR is `accepted`, `ontrack check`
reads the committed pipeline against your forge's column. In GitHub
Actions, it also reads the ruleset's required checks.
Outside it, a workflow filtered on paths leaves rule 1 unread: the check
exits 78, "not checked". On GitLab, it reads the root `.gitlab-ci.yml`.

## Consequences

### Positive

- An agent's optimization cannot leave a pull request waiting forever on
  a check, nor put a poisoned cache in a release.
- A hung run stops, and a superseded one frees its runner.

### Negative

- The pipeline a merge waits for runs on every change, even one that
  touches only documentation. Skipped jobs keep that run short.
- A trusted job rebuilds without a cache, so a release takes longer.

### Neutral

- A forge other than GitHub and GitLab is ruled by the four rules, and
  not checked.

## Alternatives Considered

### Rules added to ADR-0011

One ADR fewer. But ADR-0011 is already the longest of the track, and its
keys rule the forge, not speed.

### `dorny/paths-filter` as GitHub's detection job

Fewer lines, and it reads globs. It is one more action to pin and to
admit ([ADR-0020, adding dependencies](ADR-0020-adding-dependencies.md)),
for what `git diff` does.

### A required aggregate job

One final job that needs all others, so the ruleset names one check
whatever jobs are added. Useful, but a convention of its own: it changes
the ruleset, not the speed.

### No keys

The four rules hold without keys. But a repository picks its maximum
timeout, and one with a strict supply chain may want no cache at all.

## References

- Original to ontrack-engineering.
- [ADR-0001, ADRs](ADR-0001-record-architecture-decisions.md): how ADRs are ruled on.
- [ADR-0011, forge and CI](ADR-0011-forge-and-ci.md): the gate, the merge queue and zizmor.
- [Optimize a pipeline](https://github.com/trivoallan/ontrack-engineering/blob/main/docs/how-to/optimize-a-pipeline.md): the how-to, per forge.
- GitLab: [`interruptible`](https://docs.gitlab.com/ci/yaml/#interruptible), [`workflow:auto_cancel`](https://docs.gitlab.com/ci/yaml/#workflowauto_cancelon_new_commit), [`rules:changes`](https://docs.gitlab.com/ci/yaml/#ruleschanges), [`timeout`](https://docs.gitlab.com/ci/yaml/#timeout).
- GitHub: [skipped jobs report success](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks#handling-skipped-but-required-checks), [`concurrency`](https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#concurrency), [`timeout-minutes`](https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idtimeout-minutes).
- zizmor's [`cache-poisoning` audit](https://docs.zizmor.sh/audits/#cache-poisoning).
- Read on 2026-12-12.

**The keys.**

| Key | What it holds | Allowed values |
| --- | --- | --- |
| `pipeline.timeout` | the most minutes a job's timeout may hold | a positive whole number, or `none` for no maximum |
| `pipeline.cache` | where a job may cache | `untrusted-only` or `none` |

**`rejected` means the repository optimizes its pipeline without these
rules.** Every key is required: an empty key is not a value. The value is
written in this file and nowhere else; whoever needs it links here. See
ADR-0001 for the check command.
