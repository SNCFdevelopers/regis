# ADR Review Manifest

## ADR Review Completed

- Date: 2026-12-19
- Reviewer: Claude (agent), for Tristan Rivoallan
- Change: oci-playbooks

## In-Force ADR Context Reviewed

- docs/adr/local/0023-operator-declarations-from-signed-attestations.md - same pattern: a signer configured apart from image signers.
- docs/adr/local/0018-external-tools-as-subprocesses.md - regctl and cosign run as subprocesses; no new library.
- docs/adr/ontrack-engineering/ADR-0003-architecture.md - pulling is a driven adapter; the core loads local paths only.

## Repository-Level ADRs Created

- docs/adr/local/0025-playbooks-from-signed-oci-artifacts.md - the design of issue #1001, which Tristan Rivoallan wrote and asked to implement.

## Notes
