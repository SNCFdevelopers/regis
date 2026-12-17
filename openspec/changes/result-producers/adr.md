# ADR Review Manifest

## ADR Review Completed

- Date: 2026-12-18
- Reviewer: Claude (agent), for Tristan Rivoallan
- Change: result-producers

## In-Force ADR Context Reviewed

- docs/adr/local/0018-external-tools-as-subprocesses.md - the version is read through the `ToolRunner` port, by the adapter.
- docs/adr/local/0015-analyzers-discovered-through-entry-points.md - a plugin analyzer that declares nothing is recorded with the safe default.
- docs/adr/ontrack-engineering/ADR-0003-architecture.md - the domain declares, the application records, the adapter probes.
- docs/adr/ontrack-engineering/ADR-0005-validation.md - `producers` is declared in the report JSON Schema.

## Repository-Level ADRs Created

- None: no major durable architectural decisions were introduced by this change.

## Notes

The report schema version moves to 7, with an upgrade page, as for version 6.
