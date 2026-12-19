# ADR Review Manifest

## ADR Review Completed

- Date: 2026-12-19
- Reviewer: Claude (agent), for Tristan Rivoallan
- Change: cel-conditions

## In-Force ADR Context Reviewed

- docs/adr/local/0016-rules-in-json-logic.md - superseded by this change.
- docs/adr/local/0015-analyzers-discovered-through-entry-points.md - an analyzer that is not installed does not refuse a playbook.
- docs/adr/ontrack-engineering/ADR-0005-validation.md - paths are checked against the analyzer JSON Schemas.
- docs/adr/ontrack-engineering/ADR-0020-adding-dependencies.md - the new dependency is declared in the pull request.

## Repository-Level ADRs Created

- docs/adr/local/0024-conditions-in-cel.md - conditions in CEL, missing data `incomplete`, evaluation errors `error`. The choices it records were made by Tristan Rivoallan on the issue.

## Notes

`ruleset_hash` changes for every playbook. Nothing is deployed yet, so no migration is provided.
