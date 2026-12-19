# Design

## Context

See proposal.md. A feasibility study on the issue compared three Python implementations. `cel-expr-python` (Google) has no wheel for musl and no source distribution, so it does not install on the Alpine image, and gives no access to the syntax tree. The Rust binding has neither a type checker nor a syntax tree. `cel-python` is pure Python and exposes its syntax tree; its `google-re2` dependency builds on Alpine.

## Decisions

### D1. Track reads in the activation

Report values are wrapped in map and list types that record each key read, and each key missing or null. A condition that read a missing key is `incomplete` whatever its value. `has()` pauses the tracking. `&&` and `||` short-circuit when their left side decides, so `!has(x) || x.y` reads nothing on its right.

*Alternative rejected:* static paths only. A path built from a parameter (`results.cve[criterion.params.level + "_count"]`) is known only at evaluation.

### D2. `error` is its own status

A type error, a bad call or a non-boolean result is a bug in the playbook. Reporting it as `incomplete` would blame the image's data. An `error` rule breaches at every fail level, so a broken playbook never lets an image through.

### D3. Check paths at load time

Static paths come from the syntax tree, without the variables a comprehension binds. A `results.<analyzer>.<field>` path is resolved in the analyzer's output schema, through `$ref`, combinators and `additionalProperties`. An analyzer that is not installed is not an error (local ADR 0015).

### D4. Evaluated rules are a map by slug

`rules["cve-critical"].passed` reads one rule. A list of mappings that all carry a `slug` is exposed as a map.

## Risks

- `cel-python` refuses `int == double`, against the specification. Mitigation: the docs say so, and criteria use `double()`.
- One maintainer group. Mitigation: the engine sits behind `cel.py`, so it can be swapped.
- `google-re2` builds from source on Alpine, about 20 s. Mitigation: built in the builder stage only.
