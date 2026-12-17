# Spec Delta

## Purpose

Makes the playbook the list of what `regis analyze` computes, so that a run costs and reports only what its verdict reads.

## ADDED Requirements

### Requirement: An explicit playbook selects the analyzers
When `--playbook` is given and `--analyzer` is not, `regis analyze` SHALL run only the analyzers that at least one of the given playbooks reads. Without `--playbook`, it SHALL run every discovered analyzer.

#### Scenario: A playbook with one rule
- **WHEN** the playbook holds a single enabled rule with `provider: oci`
- **THEN** `request.analyzers` is `["metadata", "oci"]`

#### Scenario: No playbook given
- **WHEN** `regis analyze` runs without `--playbook` and without `--analyzer`
- **THEN** every discovered analyzer runs

### Requirement: What counts as reading an analyzer
A playbook SHALL be held to read an analyzer when an enabled rule names it as `provider`, when the criterion template that rule instantiates refers to `results.<name>`, when any string of the playbook refers to `results.<name>`, or when `spec.analyzers` lists it. A disabled rule SHALL NOT count, unless the evaluator merges it with an enabled entry of the same provider and slug. The `core` provider is not an analyzer.

#### Scenario: A badge condition
- **WHEN** a badge condition is `{"var": "results.size.total_bytes"}` and no rule names `size`
- **THEN** `size` runs

#### Scenario: A result that only a template shows
- **WHEN** the playbook declares `spec.analyzers: [popularity]`
- **THEN** `popularity` runs

#### Scenario: A disabled rule
- **WHEN** the only rule that names `cve` has `enable: false`
- **THEN** `cve` does not run

### Requirement: The selection never weakens a verdict
The `metadata` analyzer SHALL always run. A name that matches no discovered analyzer SHALL be ignored by the selection, and every rule that reads it SHALL stay `incomplete`, not `passed`.

#### Scenario: Malformed metadata
- **WHEN** the playbook reads only `oci` and `--meta` breaks the metadata schema
- **THEN** the command exits 3

### Requirement: The operator keeps the last word
`--analyzer` SHALL run exactly the named analyzers, whatever the playbook reads. `--skip` SHALL remove an analyzer from the selection. The progress output SHALL name the analyzers left out by the playbook.

#### Scenario: Forcing an analyzer
- **WHEN** the playbook reads only `oci` and the call passes `--analyzer oci --analyzer size`
- **THEN** `oci` and `size` run, and nothing else

### Requirement: A cached report covers what judges it, or is not served
With `--cache` and without `--analyzer`, a cached report SHALL be served only when it holds a result for every analyzer that the playbooks about to evaluate it read: the given playbooks, or the built-in one with `--evaluate`. Otherwise the image SHALL be analyzed again, and the progress output SHALL name the missing analyzers.

#### Scenario: A report cached under another playbook
- **WHEN** the cached report was produced by a playbook that reads `oci`, and the call passes `--cache` with a playbook that reads `cve`
- **THEN** the analysis runs again, and the output names `cve` as missing

#### Scenario: A partial report and the built-in playbook
- **WHEN** the cached report was produced by a playbook that reads one analyzer, and the call passes `--cache --evaluate` without a playbook
- **THEN** the analysis runs again
