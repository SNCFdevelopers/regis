# Spec Delta

## Purpose

Lets a reader of a report tell what produced each analyzer result, and whether the result can be reused later.

## ADDED Requirements

### Requirement: Every analyzer result names what it depends on
A report SHALL hold a `producers` object with one entry per analyzer present in `results`. Each entry SHALL carry `depends_on`, one of `image`, `database`, `time` or `call`. An analyzer that declares nothing SHALL be recorded as `time`, the value that allows no reuse.

#### Scenario: An inventory and an age
- **WHEN** `sbom` and `freshness` run
- **THEN** `producers.sbom.depends_on` is `image` and `producers.freshness.depends_on` is `time`

#### Scenario: A plugin that declares nothing
- **WHEN** an analyzer from a plugin sets no dependency
- **THEN** its entry has `depends_on: time`

### Requirement: A tool-backed result names the tool that ran
For an analyzer that declares a tool and called it, the entry SHALL carry `tool`, and `tool_version` when the version can be read from the binary that ran. An unreadable version SHALL leave `tool_version` out and SHALL NOT fail the analysis.

#### Scenario: A pinned tool overridden on the path
- **WHEN** the manifest pins one version of a tool and another version is first on the path
- **THEN** `tool_version` is the version of the binary on the path

#### Scenario: A tool the analyzer did not call
- **WHEN** `provenance` finds no signature to check, so the verification tool is never called
- **THEN** `producers.provenance` holds neither `tool` nor `tool_version`

#### Scenario: A tool that does not answer
- **WHEN** the version command of a tool fails or times out
- **THEN** the entry holds `tool` without `tool_version`, and the analyzer result is unchanged

### Requirement: A database-backed result names its database
The `cve` entry SHALL carry `database`, with the build date, the schema version and the checksum of the vulnerability database when the scanner reports them.

#### Scenario: A vulnerability scan
- **WHEN** `cve` runs and the scanner reports a database built on a given date
- **THEN** `producers.cve.database.built_at` is that date

### Requirement: An analyzer that failed is still recorded
An analyzer whose result is an error stub SHALL keep its entry, so that a reader knows which tool failed.

#### Scenario: A scan that times out
- **WHEN** `sbom` fails with a timeout
- **THEN** `producers.sbom` holds `tool` and `depends_on`

### Requirement: Rerunning one analyzer refreshes its entry
`regis analyze --rerun NAME` SHALL replace the entry of that analyzer and leave the others as they are. It SHALL add no `producers` object to a report that has none.

#### Scenario: A rerun of one analyzer
- **WHEN** a report holds entries for `oci` and `cve`, and `cve` is rerun
- **THEN** the `cve` entry is replaced and the `oci` entry is unchanged
