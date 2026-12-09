---
adr: "0019"
title: arc42 sections and a LikeC4 model
status: accepted
date: 2026-12-09
authors: [Tristan Rivoallan]
supersedes: []
---

# arc42 sections and a LikeC4 model

## Context and Problem Statement

`regis`, `knock` and `uske` adopt the ontrack-engineering tracks, whose architecture ADR asks for an arc42 document, one file per section under `docs/architecture/arc42/`, and a named model tool for the structure views. `regis` had one `arc42.md`, with only sections 1 and 9 written, and drew its hexagon in Mermaid in the Memory Bank.

## Considered Options

* Keep one `arc42.md` and hand-drawn Mermaid.
* Split into twelve files; draw structure views from a LikeC4 model.
* Split into twelve files; draw them from a Structurizr model.

## Decision Outcome

Split into twelve files, and draw the structure views (sections 3 and 5) from a LikeC4 model in `docs/architecture/model/`, the tool `knock` and `uske` use too. `make views` writes them into the sections as Mermaid; `make lint` validates the model and fails when a section is out of step. The CLI is a devDependency of `docs/architecture/package.json`, installed by `make ci-tools` with `npm ci --ignore-scripts`. Sequences and flows stay plain Mermaid.

### Consequences

* Good: one set of commands and one drift check across the three repositories.
* Good: the hexagon drawing no longer lives apart from the architecture document.
* Bad: a Node toolchain in `ci-tools`, for documentation only.
