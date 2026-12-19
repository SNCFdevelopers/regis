---
adr: "0024"
slug: conditions-in-cel
title: Playbook conditions are written in CEL
status: accepted
date: 2026-12-19
authors: [Tristan Rivoallan]
supersedes: [local/0016]
instructions:
  - "Write a playbook or criterion condition as a CEL string that reads `criterion.params`, never `rule.params`; test an analyzer that may not have run with `has()`, never by relying on `||` to absorb a missing field."
traits:
  conditions:
    language: cel
    engine: cel-python
    missing_data: incomplete
    evaluation_error: error
---

# Playbook conditions are written in CEL

## Status

Accepted. Supersedes [0016](0016-rules-in-json-logic.md) (rules expressed in JSON Logic).

## Context

The people who write admission rules also write Kyverno policies and
Kubernetes ValidatingAdmissionPolicies, which use [CEL](https://cel.dev). With
JSON Logic they wrote the same kind of condition in two languages. A JSON
Logic condition is also hard to read once it grows, and a misspelt field only
shows when an image is judged: the rule is `incomplete` on every image.

Issue #1002 (CEL as the condition language) studied three Python
implementations. `cel-expr-python` (Google, cel-cpp) has no wheel for musl and
no source distribution, so it does not install in the Alpine image, and it
does not expose what an expression reads. `common-expression-language` (Rust)
has no type checker and no syntax tree. `cel-python` is pure Python, exposes
its syntax tree, and lets regis track what an expression reads.

Nothing is deployed, so the contract changes without a migration period.

## Decision

A condition (criterion, tier, badge, link, checklist item, template) is a CEL
string, evaluated by `cel-python` behind `regis/core/domain/rules/cel.py`.

- A condition that reads a missing or `null` field is `incomplete`, whatever
  it returns, even where CEL would absorb the error (`error || true`).
  `has(x.y)` tests presence without reading.
- A condition that cannot be computed (a type error, a bad call, a result
  that is not a bool) has status `error`: the playbook is wrong. It breaches
  at any `--fail-level`.
- A playbook's conditions are compiled when it loads, and every
  `results.<analyzer>.<field>` they read is checked against that analyzer's
  output schema.
- Conditions read `criterion`; the `rule` alias is gone.
- regis adds two functions, `cve_count` and `days_until`, and the string
  predicates for `--meta` values (`is_true`, `is_false`, `is_url`, `is_empty`,
  `is_set`). The other JSON Logic operators are CEL built-ins and macros.

## Consequences

One language from regis to the cluster. A condition is typed by its operators,
bounded in cost (CEL has no loops), and checked against the analyzer schemas
before any image is judged.

The cost: `cel-python` needs `google-re2`, built from source in the image
(`re2-dev`, `abseil-cpp-dev`); it does not check types at load time, and it
refuses `1 == 1.0` where the CEL specification gives `true`. The engine stays
behind one module, so `cel-expr-python` can replace it once it ships musl
wheels and exposes what an expression reads.
