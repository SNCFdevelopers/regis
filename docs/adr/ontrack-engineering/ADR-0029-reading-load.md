---
adr: ADR-0029
slug: reading-load
title: Reading load
summary: >-
  Every text an agent writes has a reading budget, met by moving text to
  its layer. References name their subject, and inline code stays sparse.
  Vale warns on files.
status: proposed
revision: 1
date:
authors: []
supersedes: []
check: npx --no-install ontrack-engineering-check ADR-0029
instructions:
  - "Keep each text within its `reading.budget`, at 200 words a minute. In a file, move what does not fit to its layer. In an issue, pull request or comment, fold it in a `<details>` block whose summary says what it holds."
  - "Name what you refer to: an ADR, an issue or a pull request gets its subject next to its number. Above `reading.code_spans` per 100 words, put keys and paths in a table or a code block."
traits:
  reading:
    budget:
      adr:
      change:
      docs:
      pull_request:
      track:
      issue:
      comment:
    code_spans:
---

# Reading load

## Status

Proposed

## Context

Agents write a lot, and a person reads all of it. The fatigue has two
sources:

- **The volume.** An agent writes until it has said everything. A reader
  stops before the end: 2,000 words take ten minutes. Michael Nygard, whose
  format [ADR-0001, ADRs](ADR-0001-record-architecture-decisions.md)
  picks, asks for one or two pages.
- **The density.** Each key, path and bare ADR number is one more thing to
  decode and hold in mind.

Before this ADR, [ADR-0028, writing](ADR-0028-writing.md) held the
reading budgets. Issues and comments had none.

## Decision

**What ontrack-engineering fixes, whatever you rule:**

1. **A budget is met by moving text, not by compressing it.** A text over
   budget is not shortened sentence by sentence. What does not belong
   moves to its layer.
2. **A file moves its surplus out**, to one of three layers:
   - `instructions:`, copied into AGENTS.md and read in every session. They
     hold the rules an agent breaks on any task, three per ADR at most;
   - the body: the decision;
   - outside the file. What a check reads goes in the check's output. How
     to do a task goes in a skill or a how-to page. Measurements go in a
     page of the repository that measured them. What changed goes in the
     Revisions list.
3. **A text with no file folds its surplus.** An issue, a pull request or a
   comment has nowhere to move it. It folds it in a `<details>` block whose
   `<summary>` says what it holds. The folded part does not count.
4. **A reference names its subject.** `[ADR-0002, localization](…)`, not
   `[ADR-0002](…)`. "#269 (sentence length)", not "#269".
5. **A rule is written once.** When an instruction holds it, the body names
   it and does not repeat it.

A minute is 200 words, a rate for a reader of English as a second language.
Fenced code does not count; tables do. In this revision the rules warn.
Blocking is left to a later one, once the track's own ADRs comply.

**What ontrack-engineering recommends, and why.**

| Key | Recommended value | Reason |
| --- | --- | --- |
| `reading.budget.adr` | `2` | each of your own ADRs (`docs/adr/local/`). The imported ones are left out: you cannot edit them |
| `reading.budget.change` | `2` | each `proposal.md`, `design.md` and `tasks.md` of a change in progress (`openspec/changes/`). The archive is frozen |
| `reading.budget.docs` | `2` | each page under the documentation root, except the ADRs under `docs/adr/`. A page past two minutes holds two pages |
| `reading.budget.pull_request` | `1` | a pull request body, read once to review |
| `reading.budget.track` | empty: the value of `adr` | in a repository that publishes a track, each of its ADRs, counting only Context and Decision: the part read to rule |
| `reading.budget.issue` | `2` | an issue is read once, to decide whether to act |
| `reading.budget.comment` | `1` | a comment answers one point |
| `reading.code_spans` | `5` | inline code spans per 100 words of prose, tables and code blocks left out. It is the track's median, so half the track rewrites |

Everything below disappears when you rule, from this sentence up to the
Consequences heading, which stays. To rule, follow the steps in
[ADR-0001, ADRs](ADR-0001-record-architecture-decisions.md).

**Wire Vale**, in the same pull request. If you ruled ADR-0028 before its
revision 7, give `reading.budget` the values of `writing.reading_time`.
Your rules and sections stay as they are.

1. Commit the rules `ontrack check` prints, for each budget ruled as a
   number: `.vale/styles/ReadingTime/Adr.yml`, `Change.yml`, `Docs.yml` and
   `Track.yml`. Commit `.vale/styles/ReadingLoad/References.yml`, and
   `CodeSpans.yml` unless `code_spans` is `none`.
2. Enable them in `.vale.ini`, at `MinAlertLevel = warning`:

   ```ini
   [docs/adr/local/*.md]
   ReadingTime.Adr = YES
   ReadingLoad.References = YES
   ReadingLoad.CodeSpans = YES

   # Vale's * crosses folders: name the files, then keep the archive out.
   [openspec/changes/*/{proposal,design,tasks}.md]
   ReadingTime.Change = YES

   [openspec/changes/archive/**/*.md]
   ReadingTime.Change = NO

   # With docs.root: docs. The ADRs stay out: adr covers your own.
   [docs/**/*.{md,mdx}]
   ReadingTime.Docs = YES

   [docs/adr/*/*.md]
   ReadingTime.Docs = NO

   # In a repository that publishes a track, its ADR folder (ontrack.adr).
   [adr/*.md]
   ReadingTime.Track = YES
   ```

**The `check:` line stays.** Once this ADR is `accepted`, `ontrack check`
runs it. For each budget ruled as a number, it fails when the rule is
missing or does not match, or when no section enables it. The same holds
for the two density rules. It prints what to write. `change` needs
ADR-0016's `changes.framework: openspec`, `docs` needs ADR-0008's
`docs.root`, and `track` needs `ontrack.adr` in `package.json`. Issues,
pull requests and comments are not files: only the instructions carry
their budgets. It does not run Vale; CI does.

## Consequences

### Positive

- A text over its budget, or too dense, is reported in the pull request
  that makes it.
- Issues and comments get a budget, and a way to meet it.

### Negative

- A budget counts words, not clarity: a short text can still be
  unreadable.
- Folding can be gamed: everything goes in `<details>`. Review catches it.

### Neutral

- Parentheses and nested asides are left to the reviewer: too noisy for a
  check.

## Alternatives Considered

### Keep the budgets in ADR-0028

One ADR fewer. But ADR-0028 ran to 2,850 words, seven times its own
budget. Splitting it applies the rule to itself.

### A budget per path

More flexible than one per type, and it lets a repository leave the
imported ADRs in scope, where nothing can be done about them.

### Block from the start

The track's own ADRs do not comply yet: 24 of 28 exceed their budget.
Blocking would stop every change to them.

## References

- Original to ontrack-engineering.
- [ADR-0001, ADRs](ADR-0001-record-architecture-decisions.md): how ADRs are ruled on, and Nygard's format.
- [ADR-0028, writing](ADR-0028-writing.md): the words and the sentences, and the reading budgets before its revision 7.
- Vale: [`script` rules](https://vale.sh/docs/checks/script), [`existence` rules](https://vale.sh/docs/checks/existence).
- Read on 2026-12-12.

**The keys.**

| Key | What it holds | Allowed values |
| --- | --- | --- |
| `reading.budget` | a reading budget in minutes, under `adr`, `change`, `docs`, `pull_request`, `track`, `issue` and `comment` | a positive whole number, or `none`; `track` may be empty, which means the value of `adr` |
| `reading.code_spans` | the most inline code spans per 100 words of prose | a positive whole number, or `none` |

**`rejected` means the repository sets no reading budget.** Every key is
required: an empty key is not a value, except `budget.track`, which takes
the value of `adr`. The value is written in this file and nowhere else;
whoever needs it links here. See ADR-0001 for the check command.
