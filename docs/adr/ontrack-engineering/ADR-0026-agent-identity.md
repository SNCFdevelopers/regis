---
adr: ADR-0026
slug: agent-identity
title: Agent identity
status: proposed
revision: 2
date:
authors: []
supersedes: []
traits:
  agent:
    identity:
---

# Agent identity

## Status

Proposed

## Context

This ADR is written for a repository kept by **one person** who works with
a coding agent. While this key is empty, the agent uses **whatever GitHub
credentials it finds** on the maintainer's machine: their `gh` session,
their SSH key.

**Everything the agent does is then recorded under the maintainer's name.**
Its commits, pushes, pull requests and comments cannot be told from the
maintainer's afterwards, as [ADR-0022](ADR-0022-review-and-merge.md) says
of its merges and approvals.

**And the review stays a merge nobody enforces.** GitHub does not let a
pull request's author approve it. When the agent opens pull requests as
the maintainer, the maintainer is their author, so ADR-0022 can only be
ruled `review.by: maintainer`: the review is the maintainer's merge, and
what holds the agent back from merging is a deny entry in the agent host's
settings, which its documentation says is not a security boundary.

**An identity of its own changes both.** The agent's work is recorded under
its name. Its pull requests have an author other than the maintainer, so
the maintainer's approval is a `peer` review in ADR-0022's sense, and
GitHub refuses the merge until it is given.

**An identity is only its own if the agent cannot reach the other one.** An
agent that runs on the maintainer's machine, with the maintainer's `gh`
session readable, has two identities and picks one. Keeping its credentials
apart is part of the answer, not a detail of it.

**Not concerned:** repositories with several maintainers, ownership
(`CODEOWNERS`) and the assignment of reviewers. Where the review happens
stays ADR-0022's convention; this ADR decides who the agent is when it
proposes.

## Decision

**What ontrack-engineering recommends, and why.**

| Key | Recommended value | Reason |
| --- | --- | --- |
| `agent.identity` | `maintainer` on GitHub, `own` on GitLab (below) | on GitHub, for one person, a second identity, a token kept apart and an approval on every agent pull request cost more to set up and keep than the deny entries ADR-0022 already asks for |

On GitHub, `own` is the stronger value. It is worth its setup when **the history must
tell the agent from the person** (an audit, a repository others depend on),
or when **the person's review must be an approval GitHub enforces** rather
than a merge the agent host holds the agent back from. Rule `own` for
either reason, and say which.

**What ontrack-engineering fixes when you rule `own`, on GitHub:**

1. **The agent acts under its own GitHub identity**, a GitHub App or a
   machine account. Its commits, pushes, pull requests and comments are
   recorded under it. The identity gets the **write** role on the
   repository, not admin.
2. **Its credentials are kept apart from the maintainer's.** The session
   that runs the agent reaches the agent's token, and not the maintainer's
   `gh` session or SSH key. The token is a secret, stored as
   [ADR-0015](ADR-0015-secrets.md) says secret values are.
3. **ADR-0022 is ruled `review.by: peer`, with `review.approvals: 1`.**
   The maintainer reviews by approving the agent's latest push, and the
   agent merges once GitHub accepts the merge, as ADR-0022 allows under
   `peer`. The agent still never approves, under any account.
4. **A `Co-Authored-By` trailer labels a commit, and is not an identity.**
   It is written by whoever commits, and GitHub enforces nothing on it.

**The ruleset is ADR-0022's `peer` ruleset, with one more bypass actor.**
Under `peer`, the maintainer's own pull requests, written without the
agent, would wait for an approval nobody can give. Add the **repository
admin role** to the bypass list, beside Dependabot, in the mode **"For
pull requests only"**. The maintainer is the only admin: their pull
requests merge, and direct pushes to the default branch stay refused for
everyone. The agent's identity is not a bypass actor, so its pull requests
still wait for the approval.

**What the bypass costs.** It also lets the maintainer merge the agent's
pull request without approving it, exactly as under `maintainer`. GitHub
holds the agent to waiting for a review; it cannot hold the maintainer to
giving one.

**`own` with `review.by: maintainer`** is possible: the agent is recorded
apart, the ruleset keeps zero approvals, and the agent's write role lets
GitHub accept its merge, so the deny entry on `gh pr merge` is again the
only thing that holds it back. It buys attribution, not enforcement.

**A GitHub App or a machine account.**

| | GitHub App | Machine account |
| --- | --- | --- |
| Shows as | `your-app[bot]` | a user of its own |
| Token | an installation token that expires after one hour, minted from the App's private key; a local session needs a helper to mint it | a fine-grained personal access token, long-lived, scoped to the repository |
| Commits | shown as verified when made through the API without a custom author; a local `git push` is unsigned unless the agent signs | unsigned unless the account signs |
| Terms | none beyond creating the App | one free machine account in addition to your personal account; a person who accepts the terms is responsible for it |
| Setup | create the App, install it on the repository, keep its private key | create the account, its 2FA, invite it with the write role, keep its token |

Either satisfies the four rules. The machine account is simpler to run from
a local session; the App leaves no long-lived token behind.

**With `claude-code`** in [ADR-0017](ADR-0017-agent-tooling.md)'s
`agent.hosts`, the sandbox keeps the maintainer's credential files out of the agent's
shell commands, and permission rules keep them out of its Read tool. Both
are needed: a `sandbox.filesystem.denyRead` entry does not stop the Read
tool, and a `Read(...)` deny rule is merged into the sandbox. In
`.claude/settings.json`, beside the denies ADR-0022 asks for:

```json
{
  "permissions": {
    "deny": ["Read(~/.config/gh/**)", "Read(~/.ssh/**)"]
  }
}
```

This reaches files only. If `gh` keeps the maintainer's token in the
system keyring, as it does by default on macOS, a file rule does not reach
it: run the agent where the maintainer's credentials do not exist (a
container, another OS user, a cloud session), and hand it the agent's
token, for example as `GH_TOKEN`.

**With `opencode`** in `agent.hosts`, shell commands run without a
sandbox: a permission rule can keep a path out of its read tool, but a
shell command still reads the file. Run the agent where the maintainer's credentials do not exist,
as above, and hand it the agent's token.

**With `copilot`** in `agent.hosts`, Copilot CLI does not read the
`permissions` above, and ontrack-engineering has not verified a sandbox for it. Run
the agent where the maintainer's credentials do not exist, as above, and
hand it the agent's token.

**With [ADR-0011](ADR-0011-forge-and-ci.md)'s `forge.vendor: gitlab`, the
recommendation is `own`, with ADR-0022 `review.by: maintainer` and
`review.approvals: 0`.** On GitHub, an agent with the write role can merge,
so a required approval is what stops it. Self-managed GitLab CE requires no
approval: **the role is the only thing that refuses the agent's merge**.
Measured on GitLab CE 19.6.2 on 2026-11-30, a token with the Developer role is
refused the merge where only Maintainers may merge, and a Maintainer's token
is not. With `agent.identity: maintainer`, the agent holds a Maintainer's
credentials, and nothing on the forge keeps it from merging.

With `own` on GitLab, these rules replace the four above, rule 4 aside:

1. **The agent acts under a project access token with the Developer role**,
   never Maintainer. It can push its branches, open and rebase its merge
   requests. It can also approve its own merge request, which proves nothing
   there.
2. **The maintainer's credentials are out of the agent's reach**: their
   token, their `glab` session and their SSH key. Without this the role
   protects nothing. What follows on each agent host above holds, with
   `glab`'s configuration directory beside `~/.ssh`: for glab 1.86.0 on
   macOS, `~/Library/Application Support/glab-cli`.
3. **The agent merges nothing.** It says its merge request is green, and a
   Maintainer merges: that merge is the review.

Set the default branch as ADR-0022 says. A Maintainer can change its
protection and an instance administrator can do anything: neither is held
by these rules. **Try it on your instance before you rely on it**: in a
project made for that, with the agent's token, try to merge a green merge
request, push to the default branch, and change its protection. All three
are refused, and a Maintainer then merges the same merge request. If one
goes through, the role does not hold there: rule ADR-0026 without it, and
say so. **Not measured:** any instance but a disposable one, group access
tokens, service accounts, deploy keys, and the web interface.

Everything below disappears when you rule, from this sentence up to the
Consequences heading, which stays. To rule, follow the steps in
[ADR-0001](ADR-0001-record-architecture-decisions.md).

If you rule `own` on GitHub, rule ADR-0022 `review.by: peer` with
`review.approvals: 1` in the same commit. On GitLab, rule it
`review.by: maintainer` with `review.approvals: 0`.

**There is no check of its own.** The identity and the token's isolation
live on GitHub and on the maintainer's machine, not in a tracked file.
ADR-0022's check already reads, in CI, the approvals the ruleset requires;
it cannot see the bypass list, so the admin role's place in it is not
verified either. On GitLab, it reads no setting at all: the token's role and
the branch's protection are not verified.

## Consequences

### Positive

- An agent knows which credentials it is meant to use.
- With `own`, the history tells the agent's work from the maintainer's.
- With `own`, the forge refuses the agent's merge, whatever the agent host
  allows: GitHub until the maintainer has approved its latest push, GitLab
  always, by its role.

### Negative

- `own` costs a second identity, a token kept apart, and an approval on
  every agent pull request.
- The bypass lets the maintainer merge the agent's work unapproved, as
  under `maintainer`.

### Neutral

- With `maintainer`, nothing changes: ADR-0022's `maintainer` ruling, its
  denies and its ruleset stay the whole rule.

## Alternatives Considered

### `maintainer`

The agent acts under the maintainer's name. No setup, and no way to tell
its work apart afterwards; the deny entries protect against a mistake, not
a workaround. The recommendation for one person, for the cost reason above.

### The agent approves the maintainer's pull requests

Instead of a bypass, the agent's identity gives the approval the
maintainer's own pull requests need. ADR-0022 forbids it: the agent never
approves, under any account, and an agent's approval would make its advice
the gate.

### Every change goes through the agent

No bypass: the maintainer never opens a pull request themselves. A rule
the maintainer breaks the first time they fix a typo.

### A `Co-Authored-By` trailer alone

Free, and already common. It labels commits, enforces nothing, and does
not reach merges, pushes or comments.

### `CODEOWNERS` with a required code owner review

Routes each path to its owner, and can require that owner's approval. While
the maintainer is the only account that approves, it names the same person
the approval already comes from. It belongs to a repository with several
maintainers, as ADR-0022 says.

## References

- Original to ontrack-engineering.
- [ADR-0001](ADR-0001-record-architecture-decisions.md): how ontrack-engineering ADRs are ruled on.
- [ADR-0015](ADR-0015-secrets.md): where the agent's token is stored.
- [ADR-0017](ADR-0017-agent-tooling.md): `agent.hosts`, which decides how the credentials are kept apart.
- [ADR-0018](ADR-0018-dependencies.md): Dependabot, the other bypass actor under `peer`.
- [ADR-0022](ADR-0022-review-and-merge.md): where the review happens, which `own` lets be an approval.
- GitHub: [approving a pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/approving-a-pull-request-with-required-reviews), [creating rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository), [rules API](https://docs.github.com/en/rest/repos/rules), [installation tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app), [commit signature verification](https://docs.github.com/en/authentication/managing-commit-signature-verification/about-commit-signature-verification), [terms of service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service). Claude Code: [sandboxing](https://code.claude.com/docs/en/sandboxing), [settings](https://code.claude.com/docs/en/settings-reference). Read on 2026-11-15.

**The key.**

| Key | What it holds | Allowed values |
| --- | --- | --- |
| `agent.identity` | under whose forge identity the agent commits, pushes and opens pull requests | `maintainer`, `own` (then ADR-0022 `review.by: peer` on GitHub, `maintainer` on GitLab) |

**An empty key is not a value.** The value is written in this file and
nowhere else; whoever needs it links here. See ADR-0001 for the check
command.

**Revisions.** What changed in the convention at each revision, and what
a repository that already ruled must rule on again.

- Revision 2: with ADR-0011's `forge.vendor: gitlab`, the recommended value is `own` with ADR-0022 `review.by: maintainer`, and its rules are the three above. A repository on GitHub has nothing to rule on. A repository on GitLab that ruled `maintainer` rules again, or keeps it and says that nothing on the forge keeps the agent from merging.
