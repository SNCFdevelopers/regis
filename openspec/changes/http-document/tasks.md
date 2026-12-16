# Tasks

Build plan: T1 and T2 in parallel, then T3, then T4.

## 1. Port and adapter (T1, S)

- [ ] 1.1 Add a `DocumentFetcher` port (`fetch(url, headers, timeout) -> (body, etag, last_modified)`) and a `requests` adapter that raises on any status other than 200, a timeout or a body that is not JSON; verify with recorded-response tests for 200, 401, 404, timeout and an HTML body

## 2. Source file and paths (T2, S)

- [ ] 2.1 Parse and validate the sources file (JSON Schema), expand `${metadata.*}` with URL encoding, and refuse a template whose host would change; verify with tests for a valid file, a missing env variable and a host-changing value
- [ ] 2.2 Read dotted paths with list indexes, and apply `items` and `select`; verify with tests for found, missing and ambiguous

## 3. Analyzer, rules and CLI (T3, M)

- [ ] 3.1 Add the `document` analyzer, its schema and entry point, run outside the pool like `metadata`, and wire `--source` / `REGIS_SOURCES`; verify that `report.json` holds no token value
- [ ] 3.2 Add `days_until` and the `document-found`, `fact-in-set` and `fact-not-before` templates; verify each failure message and the `incomplete` status on an analyzer error

## 4. Documentation (T4, S)

- [ ] 4.1 Regenerate `docs/reference` and add a how-to that declares a Microsoft Graph list as a source with a read-only token; verify with `mise run lint`
