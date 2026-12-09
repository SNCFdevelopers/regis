# Risks and Technical Debts

| ID | Risk | Quality goal | Priority | Mitigation |
|----|------|--------------|----------|------------|
| RISK-01 | A failed rule does not yet always name the criterion, the observed value and the threshold, so a refusal can still need the maintainer to be understood. | 2 Explainability | High | The change that makes every refusal self-explanatory; the goal holds once it is released. |
| RISK-02 | `regis` cannot impose a vulnerability database snapshot: grype updates its database, so the same digest can get a different verdict from one day to the next. | 1 Reproducibility | Medium | The snapshot checksum is recorded in the report, so a change of verdict can be traced to a database change. Imposing a snapshot is a future capability. |
