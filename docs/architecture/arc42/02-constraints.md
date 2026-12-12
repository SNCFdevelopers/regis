# Constraints

What regis cannot choose freely. Each line links to the decision that sets it; the reasons live there.

| Constraint | Set by |
| --- | --- |
| Python is the main language; dependencies are managed with uv. | [ADR-0004](../../adr/ontrack-engineering/ADR-0004-languages.md) |
| Hexagonal architecture, its dependency rule enforced by import-linter in `mise run lint`. | [ADR-0003](../../adr/ontrack-engineering/ADR-0003-architecture.md) |
| Every data format regis reads or writes has a JSON Schema, checked at the boundary. | [ADR-0005](../../adr/ontrack-engineering/ADR-0005-validation.md) |
| Scanners (grype, syft, trufflehog, hadolint, dockle, cosign, regctl) are separate binaries called as subprocesses, at pinned versions verified by sha256. | [0018](../../adr/local/0018-external-tools-as-subprocesses.md) |
| 90 % line coverage, globally and for each file. | [ADR-0007](../../adr/ontrack-engineering/ADR-0007-tests.md) |
| GitHub hosts the code and the blocking CI; images are published to `ghcr.io/sncfdevelopers`. | [ADR-0011](../../adr/ontrack-engineering/ADR-0011-forge-and-ci.md), [ADR-0012](../../adr/ontrack-engineering/ADR-0012-delivery.md) |
| Apache-2.0 license; every dependency must be compatible. | [ADR-0023](../../adr/ontrack-engineering/ADR-0023-license.md) |
| Documentation, code, comments and commits are written in English. | [ADR-0002](../../adr/ontrack-engineering/ADR-0002-localization.md) |
| The repository is private; going public is not the maintainer's decision. This keeps CodeQL, rulesets and provenance attestations off. | issue #923 |
