---
adr: ADR-0022
slug: review-and-merge
title: Review and merge
status: accepted
revision: 4
date: 2026-12-12
authors: [Tristan Rivoallan]
supersedes: []
check: npx --no-install ontrack-engineering-check ADR-0022
instructions:
  - "Open a pull request ready for review, not as a draft, say when its checks are green, and never approve a pull request, yours or another's, under any account."
  - "When `review.by` is `maintainer`, merge nothing, even when asked to, not with `gh pr merge`, not with `--auto`, not through the API, not by pushing to the default branch, and give the maintainer the merge command instead."
  - "When `review.by` is `peer`, merge only once GitHub accepts the merge, never by working around the ruleset; when it is `agent`, merge once the checks are green."
traits:
  review:
    by: maintainer
    approvals: 0
---

# Review and merge

## Status

Accepted

## Context

May an agent approve or merge a green pull request? It acts under a person's account, so GitHub records its merge
under that person's name: the rule holds **before** the act, or not at all,
unless the agent has an identity of its own
([ADR-0026](ADR-0026-agent-identity.md)). GitHub refuses an author's own
approval, so in a repository kept by one person, that person's merge is
the review.

## Decision

`review.by` says where a person's review happens:

- `maintainer`: the merge of the one person who keeps the repository;
- `peer`: another account's approval of the latest push;
- `agent`: nowhere, for a repository nobody depends on; say why here.

`review.approvals` is `0` with `maintainer` and `agent`, `1` or more with
`peer`. It changes nothing the agent does.

**The instructions above are rules 1 to 3**: no approval ever, no merge
under `maintainer` even when asked, a merge under `peer` only once GitHub
accepts it. Also:

4. **With `agent`, the agent merges once the checks are green.**
5. **A bot a workflow runs under another ADR's ruling is not an agent
   session**: ADR-0018's automerge is that exception.
6. **A review the agent runs is advice.** It never stands in for a
   person's merge or approval.

**On GitHub, a default-branch ruleset backs the rules.**

| `review.by` | Ruleset |
| --- | --- |
| `maintainer`, `agent` | a pull request, zero approvals |
| `peer` | `review.approvals` approvals, stale approvals dismissed, the most recent push approved |

The bypass list stays empty, except Dependabot under `peer` (ADR-0018) and,
with ADR-0026's `own`, the admin role for pull requests only. With
`maintainer`, [ADR-0011](ADR-0011-forge-and-ci.md)'s `forge.gate` leaves:
with `none`, the maintainer's reading alone; with `blocking`, the pipeline
and that reading; with `informative`, the maintainer alone decides on a
red. `CODEOWNERS` routes reviews and is outside this ADR.

**Each host in [ADR-0017](ADR-0017-agent-tooling.md)'s `agent.hosts` denies
what the agent may not do**, in its committed settings.

With `claude-code`, `.claude/settings.json`. With `maintainer`:

```json
{
  "permissions": {
    "deny": ["Bash(gh pr merge:*)", "Bash(gh pr review:*)"]
  }
}
```

With `peer`, only the review deny: rule 3 needs the merge.

With `opencode`, `opencode.json`. opencode applies the last rule that
matches, so the denies go **last** in `permissions`, after any broader
`allow`. With `maintainer`:

```json
{
  "permissions": [
    { "action": "shell", "resource": "gh pr review *", "effect": "deny" },
    { "action": "shell", "resource": "gh pr merge *", "effect": "deny" }
  ]
}
```

With `peer`, only the `gh pr review *` rule.

With `copilot`, which ignores `permissions`, a `PreToolUse` hook in
`.claude/settings.json` blocks the call by exiting `2`; Claude Code runs it
too. With `maintainer`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "grep -q 'gh pr review' && { echo 'the agent never approves a pull request (ADR-0022)' >&2; exit 2; } || exit 0"
          },
          {
            "type": "command",
            "command": "grep -q 'gh pr merge' && { echo 'a person merges this pull request (ADR-0022)' >&2; exit 2; } || exit 0"
          }
        ]
      }
    ]
  }
}
```

With `peer`, only the `gh pr review` hook. With both hosts, keep both.

**With `forge.vendor: gitlab`**, measured on GitLab CE 19.6.2 on
2026-11-30: "Allowed to push and merge" is No one and "Allowed to merge" is
Maintainers. With `maintainer`, the agent's Developer role makes GitLab
refuse its merge, which needs ADR-0026's `own`. With `peer`, CE enforces no
approval: it is a convention. The denies name `glab mr approve` and, with
`maintainer`, `glab mr merge` and `glab mr accept` (glab 1.86.0):

```json
{
  "permissions": {
    "deny": ["Bash(glab mr merge:*)", "Bash(glab mr accept:*)", "Bash(glab mr approve:*)"]
  }
}
```

With `opencode`, last in `permissions`:

```json
{
  "permissions": [
    { "action": "shell", "resource": "glab mr approve *", "effect": "deny" },
    { "action": "shell", "resource": "glab mr merge *", "effect": "deny" },
    { "action": "shell", "resource": "glab mr accept *", "effect": "deny" }
  ]
}
```

With `copilot`, the same hooks on `glab mr approve`, `glab mr merge` and
`glab mr accept`. On GitLab too, the role closes the merge; the deny guards
against a mistake.

**Ruling.** Ruled by Tristan Rivoallan on 2026-12-12: the recommendation is adopted as is. The maintainer
merges; the agent never approves nor merges. Declared in `.github/settings.json`
(`required_approving_review_count: 0`).

## Consequences

### Positive

- An agent at a green pull request knows what to do, and no approval in
  a person's name comes from it.

### Negative

- With `maintainer`, every change waits for the maintainer.
- The denies guard against a mistake, not a workaround.

### Neutral

- The ruleset lives on the forge; the check reads it in CI, not its
  bypass list.

## Alternatives Considered

### One required approval for a single maintainer

GitHub refuses the author's own approval, so every merge is bypassed.

## References

- Original to ontrack-engineering.
- Claude Code [permissions](https://code.claude.com/docs/en/permissions); opencode [permissions](https://opencode.ai/docs/permissions/); GitHub [rulesets](https://docs.github.com/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets).

| Key | Allowed values |
| --- | --- |
| `review.by` | `maintainer`, `peer`, `agent` |
| `review.approvals` | `0` with `maintainer` and `agent`; `1` or more with `peer` |

**Revisions.** What changed in the convention at each revision, and what
a repository that already ruled must rule on again.

- Revision 2: `review.merge_by` is replaced by `review.by` and `review.approvals`, which also take over ADR-0011's `forge.review`. The agent never approves; with `peer` it may merge once GitHub accepts it. Rule on both keys again and delete `review.merge_by`: `forge.review: author` with `merge_by: person` becomes `maintainer` with `approvals: 0`; `forge.review: peer` becomes `peer` with the approvals your ruleset requires, at least `1`; `merge_by: agent` becomes `agent` with `approvals: 0`. Add the `Bash(gh pr review:*)` deny.
- Revision 3: the denies are required on each host of ADR-0017's `agent.hosts`, and the Decision shows the opencode rules. The keys are unchanged: nothing to rule on again; a repository whose `agent.hosts` holds `opencode` adds the denies to `opencode.json`.
- Revision 4: what `review.by` means with ADR-0011's `forge.vendor: gitlab`, and the `glab` denies. The keys are unchanged: a repository on GitHub has nothing to rule on. A repository that ruled this ADR `rejected` because its forge is GitLab may rule it again, once ADR-0011 rules `forge.vendor: gitlab`.
