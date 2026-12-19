# Reading facts from an external document

Some admission criteria are recorded outside the image: a security approval per product and major version, a support contract, a signed-off exception. The `document` analyzer reads them from an HTTP API that returns JSON, and three rules assert on what it read.

## Declare the source

Sources live in a YAML file given with `--source` (or `REGIS_SOURCES`), never in a playbook: a playbook can come from a URL, and must not choose which host receives your token.

```yaml
# sources.yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/SNCFdevelopers/regis/main/regis/schemas/document/sources.schema.json
sources:
  security-approval:
    url: "https://graph.microsoft.com/v1.0/sites/<site-id>/lists/<list-id>/items?$expand=fields&$filter=fields/Product eq '${metadata.product}'"
    auth: {header: Authorization, scheme: Bearer, env: REGIS_SOURCE_TOKEN}
    items: value                             # where the candidates are; omit for a single document
    select: {fields.Major: "${metadata.major}"}  # keep the candidate whose path equals the value
    facts:
      verdict: fields.Verdict
      valid_until: fields.Expiry
    timeout: 30                              # seconds, default 30
```

- The file is checked against the published schema [`sources`](../reference/schemas/document/sources.schema.md); the comment on its second line lets an editor check it as you type.
- `${metadata.<key>}` takes a `--meta` value. In the URL it is URL-encoded, and it cannot appear in the host.
- Paths are dotted keys, with numbers for list indexes: `fields.Verdict`, `value.0.id`.
- The token is read from the environment variable named in `auth.env`. It is never written to the report. Give regis a read-only token scoped to the one list.
- `secret_query: true` drops the query string from the URL recorded in the report.
- A source with `auth` must use `https://`. Redirects are not followed: a `3xx` answer is an error, so the token never reaches another host, whatever header carries it.

## Run it

```bash
REGIS_SOURCE_TOKEN=... regis analyze ghcr.io/acme/foo:2.4.1 \
  --source sources.yaml --meta product=foo --meta major=2 -p playbook.yaml
```

`results.document.sources.security-approval` holds `status` (`found`, `missing` or `ambiguous`), the `facts`, and what was read (URL, `ETag`, `Last-Modified`, fetch time).

## Assert on the facts

```yaml
rules:
  - {provider: document, criterion: document-found, options: {source: security-approval}}
  - provider: document
    criterion: fact-in-set
    options: {source: security-approval, fact: verdict, values: [favorable]}
  - provider: document
    criterion: fact-not-before
    options: {source: security-approval, fact: valid_until, margin_days: 30}
```

Each rule fails with its own reason: no document, an unexpected value, or a date too close. When the source cannot be read (no answer, a status other than 200, a refused token, a body that is not JSON), every rule on it is `incomplete`, never `passed`.
