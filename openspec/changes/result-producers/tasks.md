# Tasks

## 1. Declaration (S)

- [x] 1.1 Add the tool and dependency attributes to `BaseAnalyzer`, with `time` as default, and set them on each analyzer; verify with a test that lists every shipped analyzer and its expected values

## 2. Port and adapter (S)

- [x] 2.1 Add `tool_version` to the `ToolRunner` port and implement it in the subprocess adapter, cached, with a timeout; verify with tests for a version found, a failing command and a missing tool

## 3. Report (M)

- [x] 3.1 Write `producers` in the envelope, with the database of `cve`, and keep an entry for a failed analyzer; verify with use-case tests
- [x] 3.2 Declare `producers` in the report schema and move `schemaVersion` to 7; verify that a report with and without the object validates
- [x] 3.3 Refresh the entry of a rerun analyzer; verify with a rerun test

## 4. Documentation (S)

- [x] 4.1 Add an upgrade page, regenerate `docs/reference`; verify with the lint task
