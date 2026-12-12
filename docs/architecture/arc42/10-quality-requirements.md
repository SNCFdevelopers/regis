# Quality Requirements

The four quality goals, in priority order, are in [section 1](01-introduction-and-goals.md#quality-goals). The scenarios below make them testable.

| Goal | Stimulus | Expected response | Checked by |
| --- | --- | --- | --- |
| 1 Reproducibility | The same digest is evaluated 10 times with the same playbook, tool versions and vulnerability database | The same verdict 10 times; the database checksum is in `results.cve.source` | review of the report |
| 1 Reproducibility | A scanner times out | The analyzer is reported as a `tool` error and the rules that read it are `incomplete`, never passed by default | tests (`test_cve_count_by_package.py`) |
| 2 Explainability | A rule fails | The report names the criterion, the observed value and the threshold | report schema v6 (`observed`, `threshold`, `missing_keys`) |
| 3 CI integrability | A consumer reads a report | It is valid against the published schema of its `schemaVersion` | `validate()` and the report schema tests |
| 3 CI integrability | A minor or patch release | No exit code changes meaning | review; Release Please versions |
| 4 Extensibility | Someone adds an analyzer | No change to `regis/core/application` or the CLI: a class and an entry point | import-linter; the analyzer contract |
