---
adr: ADR-0004
slug: languages
title: Languages
status: accepted
revision: 1
date: 2026-10-17
authors: [Tristan Rivoallan]
supersedes: [local/SDR-0004]
traits:
  languages:
    main:
      name: Python
---

# Languages

## Status

Accepted

## Context

While this key is empty, an agent adding code to this repository does not
know which language to write it in. It infers from what it sees, and gets it
wrong as soon as the repository holds more than one. Once the value is
written, it reads it and sticks to it.

The main language is not the only language in the repository: it is the one
code is written in by default, and the one whose tooling is the reference.
A repository can hold others without changing the ruling.

## Decision

**ontrack-engineering does not choose for you, but it narrows the field.** It
recommends two languages:

| Key | Recommended value | Reason |
| --- | --- | --- |
| `languages.main.name` | `Python` or `TypeScript` | both have mature test, typing and coverage tooling, both have a schema-first validation library that ADR-0005 can recommend (`pydantic`, `zod`), and coding agents write and review both reliably |

Between the two: **TypeScript** when the repository runs in a browser or
shares code between browser and server; **Python** for scripts, data work
and services that do neither. Neither is better in the abstract.

**Another language remains possible, and is justified here**, not
elsewhere. Write what the two recommended languages did not give you: a
single static binary, a runtime constraint, an ecosystem the repository
depends on. That justification is the only thing ontrack-engineering asks in return.

**None of this is checked by a tool.** The schema checks that a value is
written, never that it is in the list: refusing a language mechanically
would make impossible the very case this section allows. Review reads your
justification, not a command.

**Ruling.** Carried over from [SDR-0004](../local/SDR-0004-languages.md),
ruled on 2026-10-17: Python, one of the two recommended languages. Observed:
`pyproject.toml` (`requires-python = ">=3.10"`, package `regis`), tooling `uv`.

## Consequences

### Positive

- An agent writes new code in the right language without inferring it.
- Validation (ADR-0005) and coverage (ADR-0007) recommendations apply
  directly to both recommended languages.

### Negative

- A repository with a good reason to use Go, Rust or another language has to
  write that reason down instead of just using it.
- Two recommended languages still leave a choice to make, and the reasons
  above only partly settle it.

### Neutral

- Secondary languages (shell scripts, SQL, configuration) are not declared
  here and do not change the ruling.

## Alternatives Considered

### `Python`

Mature test and typing tooling, `pydantic` for validation, a large
ecosystem for scripts and data work.

### `TypeScript`

One language from browser to server, gradual typing, `zod` for validation.

### `Go`

One binary to deploy, fast compilation, simple concurrency. ontrack-engineering does
not recommend it, because its repositories rarely need a
static binary and one fewer language keeps the other recommendations
shorter. It remains a valid value when justified.

### Another language

Possible, and justified in this file: what the recommended languages did not
give you.

### No main language

For a documentation, configuration or infrastructure repository. Rule
`rejected` then, and say what the repository holds instead.

## References

- [ADR-0001](ADR-0001-record-architecture-decisions.md): how ontrack-engineering ADRs are ruled on.
- [ADR-0005](ADR-0005-validation.md) and [ADR-0007](ADR-0007-tests.md): validation and coverage, which depend on this ruling.

**The key.**

| Key | What it holds | Allowed values |
| --- | --- | --- |
| `languages.main.name` | the main language, as a person writes it | `Python`, `TypeScript`, or another one justified above |

**What this key does not cover:** no test runner, test command, coverage
threshold, lint command or tool. The coverage threshold is ADR-0007's;
commands are not carried by ontrack-engineering, which does not know what your
repository runs.

**An empty key is not a value**: this one is required. The value is
written in this file and nowhere else; whoever needs it links here. See
ADR-0001 for the check command.
