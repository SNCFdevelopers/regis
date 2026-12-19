# Spec Delta

## Purpose

How regis compiles and evaluates a playbook condition.

## ADDED Requirements

### Requirement: Conditions are CEL strings checked at load
Every playbook condition SHALL be a CEL string. A condition that does not compile, or that reads a `results.<analyzer>.<field>` path absent from the output schema of an installed analyzer, SHALL refuse the playbook.

#### Scenario: A misspelt field
- **WHEN** a tier reads `results.cve.critical_cout`
- **THEN** loading the playbook fails and names the path

### Requirement: Missing data gives incomplete
A condition that reads a key the report does not hold, or holds as null, SHALL be `incomplete`, even when its value would be true. `has()` SHALL NOT count as a read.

#### Scenario: Missing data on the right of an or
- **WHEN** `results.sbom.has_sbom || results.oci.labels.x == "y"` is evaluated and `sbom` did not run
- **THEN** the rule is `incomplete` and not `passed`

#### Scenario: A guarded optional field
- **WHEN** `has(metadata.PROJECT_ID) && metadata.PROJECT_ID != ""` is evaluated without that key
- **THEN** the rule is `failed`

### Requirement: An evaluation error gives error
A condition that fails for another reason, or returns a non-boolean, SHALL give status `error`, with the error text. An `error` rule SHALL breach at every fail level.

#### Scenario: A type mismatch
- **WHEN** a condition compares a string with a number
- **THEN** the rule has status `error` and `--fail-level critical` fails
