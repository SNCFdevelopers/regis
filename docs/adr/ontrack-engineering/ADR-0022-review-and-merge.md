---
adr: ADR-0022
slug: review-and-merge
title: Review and merge
status: proposed
revision: 4
date:
authors: []
supersedes: []
check: npx --no-install ontrack-engineering-check ADR-0022
instructions:
  - "Open a pull request ready for review, not as a draft, say when its checks are green, and never approve a pull request, yours or another's, under any account."
  - "When `review.by` is `maintainer`, merge nothing, even when asked to, not with `gh pr merge`, not with `--auto`, not through the API, not by pushing to the default branch, and give the maintainer the merge command instead."
  - "When `review.by` is `peer`, merge only once GitHub accepts the merge, never by working around the ruleset; when it is `agent`, merge once the checks are green."
traits:
  review:
    by:
    approvals:
---

# Review and merge

## Status

Proposed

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

Everything below disappears when you rule, from this sentence up to the
Consequences heading, which stays. To rule, follow the steps in
[ADR-0001](ADR-0001-record-architecture-decisions.md).

**What ontrack-engineering recommends, and why.**

| Key | Recommended value | Reason |
| --- | --- | --- |
| `review.by` | `maintainer` | a person reads every change before it lands, and in a repository kept by one person, their merge is the only review GitHub allows. Rule `peer` once another account can approve |
| `review.approvals` | `0` with `maintainer`, `1` with `peer` | the number of approvals the ruleset requires, written where an agent and the check can read it |

**The `check:` line stays.** Once this ADR is `accepted`, `ontrack check`
runs it from your repository's root:

- It fails when the two keys disagree: `maintainer` or `agent` with
  `approvals` other than `0`, `peer` with `0`. With `agent`, there is
  nothing else to check.
- With `maintainer` or `peer`, it checks each host of ADR-0017's
  `agent.hosts`, and fails if one fails. The commands to deny are
  `gh pr review`, and with `maintainer` also `gh pr merge`:
  - with `claude-code`, the committed `.claude/settings.json` holds, under
    `permissions.deny`, an entry that starts with `Bash(` and the command.
    The same entry under `allow` or `ask` fails, and
    `.claude/settings.local.json` is not read;
  - with `copilot`, the committed `.claude/settings.json` holds, under
    `hooks.PreToolUse`, an entry whose `matcher` covers `Bash` (absent,
    empty, `*`, or a pattern matching `Bash`) with a `command` hook that
    contains the command. A `permissions` entry alone fails, and the check
    does not run the hook: one that names the command without blocking it
    passes;
  - with `opencode`, it reads the committed `opencode.json`, then
    `.opencode/opencode.json`, joins their `permissions` in that order, and
    replays them as opencode does: for the command alone and with an
    argument, the last rule whose `action` matches `shell` and whose
    `resource` matches the command must be a `deny`. A later `allow`, no
    rule at all, an `opencode.jsonc`, or the V1 `permission` object fails.
    `policies` and the rules outside the repository (global, agent-level)
    are not read;
  - with `agent.hosts: []`, or no accepted ADR-0017, there is no deny to
    check. ADR-0017 still holding its revision 1 key `agent.host` fails,
    with the line to write.
- In GitHub Actions only, it reads the rules active on the default branch
  through `gh api`, and fails unless they require a pull request with
  exactly `review.approvals` approvals and, with `peer`, dismiss stale
  approvals and require approval of the most recent push. Pass the job's
  token as `GH_TOKEN`. Outside GitHub Actions it says it did not read the
  ruleset.
  It reads rulesets, not classic branch protection.
- **It cannot see the bypass list**: reading it needs admin rights. Its
  output says the bypass list is not verified.
- With ADR-0011's `forge.vendor: gitlab`, the commands to deny are
  `glab mr approve` and, with `maintainer`, `glab mr merge` and
  `glab mr accept`; the `gh` denies do not count. It calls no API: its output says that protected branches are
  not read on GitLab, and the agent's role is not verified.
- `review.merge_by`, left from revision 1, fails and names `review.by`.

**The check denies nothing itself, and the deny has a ceiling.** It
protects against an agent that approves or merges by mistake, not against
one working around the rule. Claude Code and opencode both match the entry
inside a compound command (`cd x && gh pr merge 1`), and the `copilot` hook
matches the command anywhere in the call, but each matches
command text, and Claude Code's documentation says deny rules are not a security boundary:
`gh api` on the review or merge endpoint and a push to the default branch
match none of them, and `/usr/bin/gh pr merge` passes the denies though not
the hook. The ruleset above closes the merge; nothing closes an approval
made under a teammate's token except the deny or the hook.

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
