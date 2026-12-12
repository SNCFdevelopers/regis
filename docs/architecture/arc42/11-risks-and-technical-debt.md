# Risks and Technical Debt

## Risks

| ID | Risk | Quality goal | Priority | Mitigation |
| --- | --- | --- | --- | --- |
| RISK-01 | A failed rule does not yet always name the criterion, the observed value and the threshold, so a refusal can still need the maintainer to be understood. | 2 Explainability | High | The change that makes every refusal self-explanatory; the goal holds once it is released. |
| RISK-02 | regis cannot impose a vulnerability database snapshot: grype updates its database, so the same digest can get a different verdict from one day to the next. | 1 Reproducibility | Medium | The snapshot checksum is recorded in the report, so a change of verdict can be traced to a database change. Imposing a snapshot is a future capability. |
| RISK-03 | An `incomplete` rule can still satisfy a tier when its criterion does not fail closed on missing data. | 1 Reproducibility | High | Criteria fail closed ([section 8](08-cross-cutting-concepts.md#missing-data)); making every `incomplete` rule fail is an open question (#903). |

## Technical debt

| Item | Impact | Severity |
| --- | --- | --- |
| `adapters/driving/cli/commands/analyze.py` is about 870 lines (#807) | hard to change the CLI safely | Medium |
| `regis/utils/` sits outside the import-linter layers; `utils/report.py` still mixes Click and rendering | layering not enforced there | Medium |
| mypy pinned to 1.19.1, with `follow_imports=skip` on three modules to avoid an internal crash | weaker checking there | Low |
| About ten stale remote branches (April to June 2026) | noise | Low |
| The `pyproject.toml` comment on `setuptools_scm` still says "0.20.0 for now" | misleading | Low |
