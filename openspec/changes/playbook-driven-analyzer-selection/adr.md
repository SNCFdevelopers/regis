# ADR Review Manifest

## ADR Review Completed

- Date: 2026-12-17
- Reviewer: Claude (agent), for Tristan Rivoallan
- Change: playbook-driven-analyzer-selection

## In-Force ADR Context Reviewed

- docs/adr/local/0015-analyzers-discovered-through-entry-points.md - a playbook can name an analyzer that is not installed; the selection ignores it.
- docs/adr/local/0016-rules-in-json-logic.md - rules read `results.<name>`; a missing key makes the rule `incomplete`.
- docs/adr/local/0017-parallel-analysis-one-client-per-thread.md - the pool is unchanged; it receives fewer analyzers.
- docs/adr/ontrack-engineering/ADR-0005-validation.md - `spec.analyzers` is declared in the playbook JSON Schema.

## Repository-Level ADRs Created

- None: no major durable architectural decisions were introduced by this change.

## Notes

The selection stays in the driving adapter and a pure domain function, within the dependency rule of ADR-0003.
