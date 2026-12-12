# Technical Debt

## Known Debt Items

| Item | Severity | Effort | Impact | Added |
| --- | --- | --- | --- | --- |
| `adapters/driving/cli/commands/analyze.py` is 869 lines (issue #807) | Medium | Medium | Hard to change the CLI safely | 2026-12-12 |
| `regis/utils/` sits outside the import-linter layers; `utils/report.py` still mixes Click and rendering | Medium | Medium | Layering not enforced there | 2026-12-12 |
| mypy pinned to 1.19.1 with `follow_imports=skip` on three modules to dodge an internal crash | Low | Low | Weaker checking on those modules | 2026-12-12 |
| Stale remote branches (about ten, April to June 2026) | Low | Low | Noise | 2026-12-12 |
| Leftover Renovate migration items: disable Dependabot security updates, drop the orphaned required check `Repo / Dependabot critical vulns` | Low | Low | Branch protection noise | 2026-12-12 |
| `pyproject.toml` comment on `setuptools_scm` still says "0.20.0 for now" | Low | Low | Misleading | 2026-12-12 |

## Refactoring Priorities

1. Capture concrete debt items as they are discovered during development.
2. Keep documentation and Memory Bank coverage synchronized with repo changes.

## Code Smells

- No explicit code smells were identified from the high-level scan

## Cleanup Plans

- Not documented in the inspected files

## Dependency Debt

- Track dependency constraints carefully, especially `referencing` and analyzer toolchain dependencies
- mypy 1.19.1 pin (see above): retest on the current mypy and drop the overrides

## Architecture Debt

- No explicit architecture debt was identified during setup
