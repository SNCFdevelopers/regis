# Design

## Context

- Analyzers are built with `cls()` and take no playbook options; only `metadata` is built with arguments, outside the thread pool (`AnalyzeImage.run_and_evaluate`). A playbook option can reach a rule, not an analyzer.
- Rules are JSON Logic over `results.*` and `criterion.params.*` (ADR-0016). A rule that reads a missing key is `incomplete`.
- `requests` and `httpx` are already runtime dependencies. No path-expression library is.
- The first source is a SharePoint list read through Microsoft Graph: `GET .../lists/{id}/items?$filter=fields/Product eq '{product}'&expand=fields` returns `{"value": [{"fields": {...}}, ...]}`, one item per major version.

## Goals / Non-Goals

**Goals:** a criterion kept in another system becomes a playbook rule; a refusal says missing, unexpected value or expired; credentials never sit in a playbook or a report.

**Non-Goals:** any SharePoint, Graph or approval vocabulary in the code; writing to the source; deciding who may approve.

## Decisions

### D1. A core analyzer, not a plugin

`document` ships in regis. It needs no new dependency, and its fail-closed behavior has to match the other analyzers. A plugin would still be possible through the `regis.analyzers` entry point (ADR-0015), but it would move credentials handling out of the code regis reviews.

*Alternative:* a plugin package. Rejected for the first version; nothing stops a second, private implementation later.

### D2. Sources live in a file named on the command line

```yaml
# sources.yaml
sources:
  security-approval:
    url: https://graph.microsoft.com/v1.0/sites/{site}/lists/{list}/items?$expand=fields&$filter=fields/Product eq '${metadata.product}'
    auth: {header: Authorization, scheme: Bearer, env: REGIS_SOURCE_TOKEN}
    items: value                    # where the candidates are; omit for a single document
    select: {fields.Major: "${metadata.major}"}   # keep the candidates whose path equals the value
    facts:
      verdict: fields.Verdict
      valid_until: fields.Expiry
```

Given with `--source sources.yaml` (repeatable, `REGIS_SOURCES`). The token is read from the named environment variable at fetch time and never written to the report. Variables come only from `metadata`, are URL-encoded, and cannot change the scheme or host of the template.

*Alternative:* sources in the playbook. Rejected: a playbook can be fetched over https, and it would then choose which host receives the token.

### D3. Paths are dotted keys with list indexes

`fields.Verdict`, `value.0.fields.Expiry`: the same syntax as JSON Logic `var`, read by a dozen lines of code. A missing path gives no fact, not an error.

*Alternative:* JMESPath or JSONPath. Rejected until a source needs filtering that `items` plus `select` cannot express; either can be added as an explicit `path_language` later.

### D4. Status, then facts

After `items` and `select`, zero candidates is `missing`, one is `found`, more than one is `ambiguous` (facts are not extracted). Results: `results.document.sources.<source>.{status, candidates, facts, read: {url, etag, last_modified, fetched_at}}`; the `sources` level keeps a source name from colliding with the `analyzer` or `error` keys. The URL is recorded without its query string when the template marks it `secret_query: true`.

### D5. Three rule templates, each with its own reason

| Template | Params | Fails with |
| :--- | :--- | :--- |
| `document-found` | `source` | "no document" or "N candidates, expected one" |
| `fact-in-set` | `source`, `fact`, `values` | "`verdict` is `defavorable`, expected one of …" |
| `fact-not-before` | `source`, `fact`, `margin_days` (0) | "`valid_until` 2027-01-31 is less than 30 days away" |

`fact-not-before` uses a new JSON Logic operation, `days_until(date)`, which returns the number of days from today to an ISO date, or nothing for a value that is not a date (the rule then fails, and its message shows the value). A fact or a source that is absent makes the rule `incomplete`.

### D6. Errors fail the analyzer

HTTP status other than 200 (404 included: a lookup URL that does not exist is a configuration error, not a missing document), a timeout (the source's `timeout`, 30 seconds by default), a refused token or a body that is not JSON: the analyzer raises, the report records the error, and every rule on `results.document` is `incomplete`.

### D7. No cache

A run reads each source once. A daily screening of a few dozen images does not need more.

## Risks / Trade-offs

- A token with broad Graph rights is handed to regis. Mitigation: the how-to asks for a token scoped to the one list, read-only.
- `select` equality on strings only: a source that stores the major version as a number needs the value quoted the same way. Accepted; a type can be added to `select` later.
- `metadata` becomes an input to a network call. Variables are URL-encoded and only fill the path and query, so they cannot redirect the token to another host.

## Migration Plan

Additive. Nothing changes for a run without `--source`.

## Open Questions

None left. Ruled on 2026-12-16 when the change was applied: the analyzer is named `document`, and a rule on a source that no `--source` file declares is `incomplete` (no exit 3), like any rule that reads a missing key.
