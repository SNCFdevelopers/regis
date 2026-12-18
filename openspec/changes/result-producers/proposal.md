# Proposal

Issue served: SNCFdevelopers/regis#977

## Why

`regis evaluate` replays a playbook on a report made earlier, so a new playbook can judge an image again without a new scan. The replay is only as good as the report, and the report does not say what produced each result.

Three analyzers record the version of their scanner, each in a field of its own. Three others run a tool and record nothing. No result says whether it still holds tomorrow: an inventory of packages depends on the image alone, a list of vulnerabilities on today's database, an image age on today's date. A reader cannot tell which results are safe to reuse.

## What Changes

- The report gains a `producers` object, keyed by analyzer name. Each entry says what the result depends on, and, for an analyzer that runs a tool, the tool and the version that ran.
- The dependency is one of four values: the image alone, a database, the date of the run, or the call itself.
- The vulnerability entry also names the database it was matched against.
- The version is read from the binary that ran, not from the pinned manifest: a tool found on the path can differ from the pin.
- The report `schemaVersion` becomes 7. The change is additive.

Out of scope, each for its own change: a digest of the inputs an analyzer was given, which waits for analyzers to declare their inputs; and a warning from `regis evaluate` when it replays a result that has aged.

## Capabilities

### New Capabilities

- `result-producers`: what a report records about the origin of each analyzer result.

### Modified Capabilities

## Impact

```
regis/core/domain/analyzers/*.py           each analyzer declares its tool and dependency
regis/core/ports/tool_runner.py            new capability: the version of a tool
regis/adapters/driven/tools/               reads it from the binary
regis/core/application/analyze_image.py    writes the producers object
regis/schemas/report/report.schema.json    producers, schemaVersion 7
docs/upgrade, docs/reference               upgrade page, regenerated reference
```

The existing version fields of the three analyzers stay. No new dependency.
