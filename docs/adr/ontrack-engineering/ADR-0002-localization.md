---
adr: ADR-0002
slug: localization
title: Localization
status: accepted
revision: 1
instructions:
  - "Write documentation, commit messages, code and comments in the language the matching `localization.language` key rules (`localization.language.default` when that key is empty) from the first draft, and never write English first to translate it."
date: 2026-12-12
authors: [Tristan Rivoallan]
supersedes: [local/SDR-0002]
traits:
  localization:
    language:
      default: english
      documentation:
      commits:
      code:
      comments:
---

# Localization

## Status

Accepted

## Context

While these keys are empty, an agent writing in this repository does not
know which language to name a function in, which language to comment in,
or how to write a commit message. It guesses, and guesses differently each
time. Once the values are written, it reads and applies them without asking
you again.

The convention exists because each medium has different readers.
Documentation is read by the people who use and maintain the repository; a
symbol by anyone who reads the code, including tools; a comment by whoever
rereads a function in six months; a commit message by whoever walks the
history in two years. "The same language everywhere" is a value, but it
is one you choose, and `default` is where you say it.
Which words to use within a language is
[ADR-0028](ADR-0028-writing.md)'s.

## Decision

**What ontrack-engineering recommends, and why.** One default language, no
overrides:

| Key | Recommended value | Reason |
| --- | --- | --- |
| `default` | `english` | the repository may be read by anyone, and by agents and tools whose default language is English; one language means no rule to remember |

`documentation`, `commits`, `code` and `comments` are left empty: they take
`default`. **Only fill one of those four to depart from the default.**
Otherwise leave it empty, which keeps the decision readable at a glance.
Removing the key says the same thing, and both forms pass the check.

**This recommendation does not bind your repository.** It exists so there
is something to react to instead of a blank page: keep it, amend it or set
it aside. A team that works in French and writes for itself has good
reasons to rule `default: french` with `code: english`.

**Ruling.** The recommendation is adopted as is: English for everything,
with no override. First carried over from
[SDR-0002](../local/SDR-0002-localization.md) (2026-10-17), which ruled
`commits: french`; revised by Tristan Rivoallan on 2026-12-12 to put commit
messages, and pull request titles and bodies, in English too. `regis` is a
public repository read outside the team; code, comments, README and `docs/`
were already in English.

No trait carries the language of pull requests: it is recorded here. Commit
messages already in the history stay as they are. The French SDRs
(`docs/adr/local/SDR-*`) and the French Memory Bank (`docs/memory-bank/`)
are a legacy: they are not rewritten, and new content in them is written in
English.

## Consequences

### Positive

- An agent never has to guess the language of a name, a comment, a commit,
  a pull request or a page.
- Contributors who do not read French can read and contribute to
  everything new.

### Negative

- A French-speaking maintainer writes commit messages and pull requests in
  a second language, which is slower and loses nuance.
- The history mixes languages: French commits before 2026-12-12, English
  after; the French SDRs and Memory Bank stay as a legacy that only this
  page explains.

### Neutral

- Changing the ruling later means rewriting documentation, not code: the
  history keeps the old commit language either way.

## Alternatives Considered

### Everything in French

Documentation, commits, symbols and comments in French. Natural for a
French-speaking team writing for itself, but symbols in French read oddly
next to every library and API, and the repository closes itself to
non-French readers.

### French prose, English symbols

`default: french`, `code: english`. A good fit
for a French-speaking team; ontrack-engineering does not recommend it because its
repositories are written for a wider audience, and two languages means one
more rule to apply.

### Another split

The four overrides are independent: nothing forces them to line up, for
example English code and comments with French documentation. Each extra
override is one more thing to remember.

## References

- [ADR-0001](ADR-0001-record-architecture-decisions.md): how ontrack-engineering ADRs are ruled on.

**The keys.**

| Key | What it holds | Allowed values |
| --- | --- | --- |
| `default` | the language of everything not overridden below | `french`, `english` |
| `documentation` | documentation, if it differs from the default | `french`, `english` |
| `commits` | commit messages, if they differ | `french`, `english` |
| `code` | symbols (functions, classes, variables), if they differ | `french`, `english` |
| `comments` | code comments, if they differ | `french`, `english` |

**Only `default` is required.** The other four are overrides: an empty or
removed key means "same as `default`", and that is a value, not an
oversight. The value is written in this file and nowhere else; whoever needs
it links here.

**Checking.** The schema refuses an empty `default` and names it, and lets
an empty override pass. It does not see a removed `default`: an absent key
passes, and only review catches it. See ADR-0001 for the command.
