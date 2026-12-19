# Conditions in CEL

Playbook conditions are now written in [CEL](https://cel.dev) (Common
Expression Language) instead of JSON Logic. A condition is a plain string. This
covers every condition: criteria, inline rule conditions, tiers, badges, links,
checklist `show_if` and `check_if`, and templates.

## What changed

| Before (JSON Logic) | After (CEL) |
|---|---|
| `{ ">": [{ var: rules_summary.score }, 90] }` | `rules_summary.score > 90` |
| `{ "==": [{ var: results.cve.critical_count }, 0] }` | `results.cve.critical_count == 0` |
| `{ "in": [{ var: request.registry }, [docker.io, quay.io]] }` | `request.registry in ["docker.io", "quay.io"]` |
| `{ "!!": [{ var: metadata.PROJECT_ID }] }` | `has(metadata.PROJECT_ID) && metadata.PROJECT_ID != ""` |
| `{ "==": [{ var: rules.cve-critical.passed }, true] }` | `rules["cve-critical"].passed` |
| `{ "and": [A, B] }`, `{ "or": [A, B] }`, `{ "!": A }` | `A && B`, `A \|\| B`, `!A` |
| `{ "cve_count": [...] }` | `results.cve.vulnerabilities.filter(v, ...).size()`, see [CVE filters in CEL](cve-filters-in-cel.md) |
| `{ "days_until": [{ var: x }] }` | `days_until(x)` |

Other changes that come with it:

- **Conditions are checked when the playbook loads.** A syntax error, or a
  `results.<analyzer>.<field>` path that the analyzer's output schema does not
  declare, refuses the playbook. A misspelt field no longer turns a rule into a
  silent `incomplete`.
- **A new rule status, `error`.** A condition that fails for a reason other
  than missing data (comparing a string with a number, a result that is not a
  boolean) gives `status: error` with an `error` field. An `error` rule breaches
  at every `--fail-level`: it is a bug in the playbook, not a verdict on the
  image.
- **Missing data stays `incomplete`.** A condition that reads a field the
  report does not hold is `incomplete`, even when CEL would absorb the missing
  field, for example on the right of `||`. `has()` does not count as a read.
- **Metadata is no longer exempt.** JSON Logic read an absent `metadata.*` key
  as false. CEL reads it as missing data. Test optional metadata with `has()`
  first.
- **The `rule` alias is gone.** Conditions and messages read the bound
  criterion as `criterion.*` only.
- **Integers and doubles do not compare.** `1 == 1.0` is an error in regis's
  CEL engine. Write `double(x)` or a double literal (`90.0`) when the field is a
  double.
- **The `jsonlogic.schema.json` schema is removed.** The playbook schema
  declares a condition as a non-empty string.
- **`ruleset_hash` changes** for every playbook, because the conditions it
  hashes are new strings.

## Action required

- **Playbook authors:** rewrite every condition in CEL, using the table above.
  The [criteria reference](../reference/rules/) shows the CEL condition of
  every criterion regis ships. `regis playbook migrate` renames `rule.` to `criterion.` in CEL
  conditions, but does not translate JSON Logic.
- **Report consumers:** accept `error` as a rule status, next to `passed`,
  `failed` and `incomplete`.
