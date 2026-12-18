# Proposal

Issue served: SNCFdevelopers/regis#976

## Why

`regis analyze` runs every analyzer it discovers, whatever the playbook reads. With the default playbook, five analyzers run although no rule reads them. Each one costs registry and network calls, and each one adds results the verdict does not rest on. The only remedy is a hand-written `--analyzer` or `--skip` list, which drifts from the playbook.

## What Changes

- With a playbook option and no analyzer option, regis runs only the analyzers those playbooks read.
- A playbook reads an analyzer in three ways: an enabled rule names it as provider, an expression refers to its results, or a new `spec.analyzers` field lists it. The field is for results that only a template shows.
- The `metadata` analyzer always runs: it validates the caller's metadata, and a malformed call must still exit 3.
- The analyzer option keeps its meaning (run exactly these), and the skip option still removes from the selection.
- The progress output names the analyzers left out.
- Without a playbook option, nothing changes: every analyzer runs.

Out of scope: reusing results between runs, and stopping at the first failed rule.

## Capabilities

### New Capabilities

- `analyzer-selection`: which analyzers `regis analyze` runs.

### Modified Capabilities

## Impact

**Behaviour change** for callers that pass a playbook: the report holds fewer analyzer results. A caller that reads a result no rule reads lists it in the playbook, or names it with the analyzer option.

```
regis/core/domain/playbook/selection.py              new, the selection
regis/core/application/playbook_runner.py            loads the playbooks for it
regis/adapters/driving/cli/commands/analyze.py       wiring and progress line
regis/schemas/playbook/v1alpha1/playbook.schema.json spec.analyzers
docs/reference, docs/usage/custom-playbook.md        regenerated, documented
```

No new dependency.
