# Proposal

Issue served: SNCFdevelopers/regis#1002

## Why

Playbook conditions are JSON Logic trees. They are hard to read and write in YAML, they carry custom operators that only regis knows, and a misspelt field is found only at evaluation time, as a silent `incomplete`. CEL is a typed expression language, written as one line, with a published specification and implementations in several languages.

## What Changes

- **BREAKING** Every condition (criterion, inline rule, tier, badge, link, checklist, template) is a CEL string. JSON Logic is no longer accepted, and `jsonlogic.schema.json` is removed.
- The engine is `cel-python`. regis tracks the fields a condition reads, so missing data still gives `incomplete`, even where CEL would absorb it. `has()` is not a read.
- **BREAKING** A condition that fails for another reason gives a new rule status, `error`, which breaches at every fail level.
- Conditions are compiled when the playbook loads. `results.<analyzer>.<field>` paths are checked against the analyzer output schemas.
- **BREAKING** The `rule` alias of `criterion` is removed. Absent metadata is no longer read as false.
- The custom operators become CEL functions: `cve_count`, `days_until`, `is_true`, `is_false`, `is_url`, `is_empty`, `is_set`.

## Capabilities

### New Capabilities

- `playbook-conditions`: how regis compiles and evaluates a playbook condition.

### Modified Capabilities

## Impact

```
regis/core/domain/rules/cel.py, check.py   new: engine and load-time check
regis/core/domain/rules/evaluator.py       rules, functions, error status
regis/core/domain/playbook/                tiers, badges, links, checklists, loader
regis/core/domain/analyzers/*.py           criteria rewritten in CEL
regis/schemas/                             condition is a string, error status
regis/playbooks, regis/cookiecutters       shipped playbooks rewritten
Dockerfile                                 google-re2 built on Alpine
```

New dependency: `cel-python`, with `google-re2`, `lark`, `pendulum` and `jmespath`. `json-logic-qubit` is removed.
