# Spec Delta

## Purpose

Lets a playbook require facts recorded in an external system, such as an approval, without regis knowing that system.

## ADDED Requirements

### Requirement: Sources are configured outside the playbook
The `document` analyzer SHALL read its sources only from the files given with `--source` or `REGIS_SOURCES`. A source SHALL take its credentials from an environment variable named in the file, and the credential SHALL NOT appear in the report. URL template variables SHALL come from the report metadata, URL-encoded, and SHALL NOT change the scheme or host of the URL.

#### Scenario: Token stays out of the report
- **WHEN** a source declares `auth: {header: Authorization, scheme: Bearer, env: REGIS_SOURCE_TOKEN}` and the run succeeds
- **THEN** the request carries `Authorization: Bearer <value of REGIS_SOURCE_TOKEN>`, and no part of that value appears in `report.json`

#### Scenario: A metadata value cannot move the host
- **WHEN** the template is `https://api.example.test/items/${metadata.product}` and `--meta product=evil.test/x`
- **THEN** the request goes to `api.example.test`, with the value encoded in the path

### Requirement: A source resolves to found, missing or ambiguous
After applying `items` and `select`, the analyzer SHALL report `status: found` with the extracted facts for one candidate, `status: missing` for none and `status: ambiguous` for several, without facts in the last two cases.

#### Scenario: One approval per major version
- **WHEN** the list holds items for majors 1 and 2 of `product=foo` and the run gives `--meta major=2`
- **THEN** `results.document.sources.security-approval.status` is `found` and `facts.verdict` is the major 2 item's verdict

#### Scenario: Two candidates
- **WHEN** two items match the selector
- **THEN** the status is `ambiguous`, and `document-found` fails with a message that names the count

### Requirement: Each assertion fails with its own reason
`document-found`, `fact-in-set` and `fact-not-before` SHALL each fail with a message that names the source, the fact and the observed value, so that a refusal says whether the document is missing, holds an unexpected value or has expired.

#### Scenario: Expired approval
- **WHEN** `valid_until` is 10 days from today and `fact-not-before` has `margin_days: 30`
- **THEN** `fact-not-before` fails with a message that gives the date, while `document-found` and `fact-in-set` pass

### Requirement: A source that cannot be read never passes
An HTTP status other than 200, a timeout, a refused credential or a body that is not JSON SHALL make the analyzer fail, and every rule that reads `results.document` SHALL be `incomplete`, not `passed`.

#### Scenario: Source unreachable
- **WHEN** the source host does not answer within the source's `timeout`
- **THEN** the report records the analyzer error, and the three rules on that source are `incomplete`
