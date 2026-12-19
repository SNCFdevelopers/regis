# Rules and criteria

Rules are the evaluation heart of Regis. A **rule** is the policy decision your
playbook makes: it binds a reusable **criterion** to concrete options, a severity
level, and a tier. Criteria are shipped by [analyzers](./analyzers.md); rules are
written by you in a [playbook](./playbooks.md). Their results feed into the
overall [score](./scoring.md).

## The four-layer model

Regis separates _what an analyzer detects_ from _the policy you enforce_ through
four layers. Read the chain from the bottom up: evidence is aggregated into
measurements, measurements are evaluated by conditions, and conditions are bound
into decisions.

```mermaid
flowchart TD
    F(["`**finding**
    a raw detection
    (a CVE, a leaked secret)`"])
    M(["`**metric**
    an aggregate measurement
    (critical_count, has_sbom, score)`"])
    C(["`**criterion**
    a reusable parameterized condition
    shipped by an analyzer`"])
    R(["`**rule**
    the policy decision
    (criterion + options + severity + tier)`"])

    F -->|aggregated into| M
    M -->|evaluated by| C
    C -->|bound into| R
```

| Layer         | What it is                                                                                                                                                                     | Who owns it |
| :------------ | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------- |
| **finding**   | A raw detection of a problem (a CVE on a package, a leaked secret). Evidence for drill-down.                                                                                   | Analyzer    |
| **metric**    | An aggregate measurement an analyzer exposes (`critical_count`, `has_sbom`, `score`). Lives under `results.<analyzer>.<metric>`. **This is what criteria evaluate.**           | Analyzer    |
| **criterion** | A reusable, parameterized _condition_ shipped by an analyzer (for example, the `cve-count` criterion). Policy-neutral: it carries a CEL `condition` plus open `params`.        | Analyzer    |
| **rule**      | The policy _decision_: a criterion bound to concrete options, a severity `level`, and a tier. This is what you write in a playbook.                                            | You         |

> [!NOTE]
> SBOM **components** are inventory, not findings — having a package is not, by
> itself, a problem. See
> [Analyzers](./analyzers.md#what-an-analyzer-exposes).

## Criteria vs. rules

A **criterion** is policy-neutral. The `cve-count` criterion knows _how_ to count
vulnerabilities at a given severity and compare the count against a threshold, but
it does not decide _which_ severity matters or _how many_ are too many. Those are
policy choices.

A **rule** makes those choices. You build a rule by binding a criterion to:

- concrete **options** (the values its `params` take — for example, `level: critical`, `max_count: 0`). The playbook schema describes each criterion's options: a wrong type, a value out of range or an unknown option is refused when the playbook loads;
- a severity **level** (`critical`, `high`, `warning`…) that drives scoring;
- the **tier** it contributes to.

The same criterion can back many rules. A single `cve-count` criterion can be
bound once to forbid all critical CVEs and again to tolerate up to ten
high-severity CVEs.

## How rules are evaluated

When `regis` runs an analysis, the rules engine:

1. **Builds the criterion catalogue** — the reusable, parameterized conditions
   shipped by every analyzer that participated in the run, plus the core
   `registry-domain-whitelist`. The catalogue is _not_ evaluated on its own.
2. **Resolves the playbook's declared rules** against that catalogue. The
   evaluated set is exactly what the playbook declares: there is no implicit
   inheritance of analyzer defaults.
3. **Evaluates** each active rule's condition against the analysis report using [CEL](https://cel.dev).
4. **Interpolates** pass/fail messages with live report values.
5. **Produces** a scored rules report.

```mermaid
flowchart TD
    A(["`**Analyzers**
    cve · oci · dockle …`"]) -->|expose metrics| B[(Analysis Report)]
    A -->|ship criteria| D[(Criterion Catalogue)]
    D --> C{Rules Engine}
    B --> C{Rules Engine}
    E(["`**Playbook rules**
    your criterion bindings`"]) --> C
    C --> F{For each rule}
    F -->|evaluate CEL| G{Passed?}
    G -->|yes| H[Pass — interpolate message]
    G -->|no| I[Fail — interpolate message]
    H & I --> J[(Rules Report\nscore · by_tag · results)]
```

## The criterion catalogue

Each analyzer ships reusable **criterion templates** (e.g. `cve:cve-count`,
`oci:max-size`). These templates are a catalogue you bind from a playbook — they
are **never evaluated unless a playbook declares them**. To evaluate one, add a
rule under `spec.rules` that binds the criterion:

> [!TIP]
> For the full list of standard criteria, their parameters, and condition details,
> see the [Rules Reference](../reference/rules/README.md).

You can inspect the catalogue at any time from the CLI:

```bash
# List all criteria in the catalogue (table)
regis rules list

# Show the full definition of a specific criterion
regis rules show cve-count
```

## Writing rules in a playbook

Add a `rules` list under `spec` in your `playbook.yaml` to declare, bind, or
customize rules.

### Binding a catalogue criterion

Reference a criterion from the catalogue by its `provider` and `criterion` key.
Set the level, options, or messages you want to enforce:

```yaml
spec:
  rules:
    # Demote critical CVE rule to a warning
    - provider: cve
      criterion: fix-available
      level: warning
      messages:
        fail: "${results.cve.fixed_count} patchable vulnerabilities found — please fix soon."

    # Disable a rule entirely
    - provider: oci
      criterion: platforms-count
      enable: false

    # Restrict to your private registry only
    - provider: core
      criterion: registry-domain-whitelist
      options:
        domains: ["my-private-registry.example.com"]
```

> [!NOTE]
> The `criterion:` key replaces the older `rule:` key, which referenced the same
> thing. `rule:` still works as a deprecated alias and emits a warning. To migrate
> existing playbooks automatically, run `regis playbook migrate` — see the
> [migration guide](../upgrade/rule-to-criterion.md).

### Binding a criterion several times

Many criteria are designed to be bound multiple times with different options. Use
`provider` + `criterion` + `options` to create a named rule. Give each binding its
own `slug`:

```yaml
spec:
  rules:
    # Block any critical CVEs
    - provider: cve
      criterion: cve-count
      slug: cve-critical
      options:
        level: critical
        max_count: 0

    # Allow up to 10 high-severity CVEs
    - provider: cve
      criterion: cve-count
      slug: cve-high-tolerance
      options:
        level: high
        max_count: 10
```

When no `slug` is provided, the engine generates one automatically from the
criterion name and the `level` option (for example, `cve-count.critical`).

> [!NOTE]
> Criteria such as `cve/cve-count`, `hadolint/severity-count`, or
> `dockle/severity-count` are multi-purpose. Rather than shipping one hard-coded
> rule per severity, a single criterion can be bound as many times as you need.

### Requiring a signature from a known signer

`provenance/signed-by` passes only when cosign has verified a signature on the image by one of the listed signers. Each signer is an exact pair: the certificate identity and its OIDC issuer. Regis finds signatures in both cosign layouts, the cosign v2 `.sig` tag and cosign v3 Sigstore bundles stored as OCI referrers. Having a signature is not enough: the rule fails when no listed pair matches a verified signature. It is `incomplete` when a lookup or the verification could not run, for example when the registry errored or the Sigstore trust root was unreachable.

```yaml
spec:
  rules:
    - provider: provenance
      criterion: signed-by
      slug: signed-by-regis-ci
      options:
        signers:
          - identity: https://github.com/SNCFdevelopers/regis/.github/workflows/release.yml@refs/heads/main
            issuer: https://token.actions.githubusercontent.com
```

Verification needs `cosign` (baked into the `full` image, fetched on first use in `slim`). Without access to the Sigstore TUF repository, point `REGIS_COSIGN_TRUSTED_ROOT` at a Sigstore `trusted_root.json`.

#### Signatures made with a key

A signature made with a key (`cosign sign --key`, or a KMS such as `hashivault://`, `awskms://`, `gcpkms://`) has no certificate, so it names no signer. Regis checks it against the public keys you trust: list their PEM files in `REGIS_COSIGN_PUBLIC_KEYS`, separated by `:` (`;` on Windows), like `PATH`. Regis reads only these files and never calls the KMS that holds the private key.

`cosign sign --key` writes an entry to the transparency log by default, and regis checks it: the entry proves when the signature was made. A signer that writes no entry (`--tlog-upload=false`, or a KMS signer with no Rekor configured) needs `REGIS_COSIGN_KEY_IGNORE_TLOG=true`. Without a log, nothing tells a signature made before a key leaked from one made after: keep rotations short and re-sign rather than trust an old key for long. For a private Rekor, point `REGIS_COSIGN_TRUSTED_ROOT` at its trusted root.

A verified key signer is reported as the fingerprint of its public key, `sha256:` followed by the hex SHA-256 of its DER SubjectPublicKeyInfo. List it in `signers` next to keyless pairs:

```yaml
        signers:
          - key: sha256:3f0c…  # openssl pkey -pubin -in admission.pub -outform DER | sha256sum
```

The fingerprint is lowercase hex: the playbook schema rejects any other form. To rotate a key, trust the old and the new public key and list both fingerprints until everything still in use is signed with the new one. A listed key that cannot be read or checked makes the rule `incomplete`, not `failed`, unless another listed signer already passes it; the other keys are still tried.

### Adding a fully custom rule

You can define completely new rules with arbitrary CEL conditions instead of
binding a shipped criterion. Metrics are read from the `results.*` namespace:

```yaml
spec:
  rules:
    - slug: company-label-required
      description: Image must carry the company owner label.
      level: critical
      tags: [compliance]
      condition: '"my-company.owner" in results.oci.platforms[0].labels'
      messages:
        pass: "Company label is present."
        fail: "Missing 'my-company.owner' label."
```

## Referencing meta in rules

Values passed via `regis analyze --meta <key>=<value>` are exposed to rules under
the **`metadata.*`** namespace (the canonical path). The key's dotted notation
becomes a nested structure:

```bash
regis analyze nginx:latest \
  --meta ci.platform=github \
  --meta ci.job.url=https://github.com/org/repo/actions/runs/42
```

is addressed in a rule as `metadata.ci.platform` and `metadata.ci.job.url`.

### Optional values

Meta is user-provided, so a key may be absent. Reading an absent key makes the
rule `incomplete`, as a missing `results.*` does. Test its presence with
`has()`, which does not read it:

```yaml
spec:
  rules:
    - slug: ci-job-url-required
      description: A CI job URL must be provided and well-formed.
      level: warning
      tags: [provenance]
      condition: has(metadata.ci) && has(metadata.ci.job.url) && is_url(metadata.ci.job.url)
      messages:
        pass: "CI job URL is present and valid."
        fail: "Provide a valid --meta ci.job.url."
```

Since all `--meta` values are strings, the `is_true` / `is_false` helpers
interpret boolean flags:

```yaml
condition: is_true(metadata.gate.enabled)
```

### Well-known fields

Regis recognizes these standard fields (validated against
`schemas/meta/well-known.schema.json`); any other field is accepted as-is:

| Field                  | Type         | Notes                 |
| :--------------------- | :----------- | :-------------------- |
| `metadata.ci.platform` | enum         | `github` or `gitlab`. |
| `metadata.ci.job.id`   | string       | CI job identifier.    |
| `metadata.ci.job.url`  | string (uri) | CI run URL.           |

## Rule evaluation mechanics

### CEL conditions

Rule conditions are [CEL](https://cel.dev) expressions that return a bool, the
language Kubernetes ValidatingAdmissionPolicies and Kyverno use. A condition
reads `request.*`, `results.*` (analyzer **metrics**, for example
`results.cve.critical_count`), `metadata.*` and `criterion.params.*` (the bound
criterion's options).

```cel
results.cve[criterion.params.level + "_count"] <= criterion.params.max_count
!results.sbom.licenses.exists(l, l in criterion.params.blocklist)
criterion.params.platforms.all(p, p in results.oci.platforms_supported)
```

Three rules hold whatever the expression:

- A condition that reads a missing or `null` field is `incomplete`, never
  `passed`, even where CEL would absorb the error (`results.sbom.has_sbom ||
  true`). `has(results.sbom)` tests presence without reading, so
  `!has(results.sbom) || results.sbom.has_sbom` passes when sbom did not run.
- A condition that cannot be computed (`1 + "a"`, a result that is not a bool)
  has status `error`: the playbook is wrong. It breaches at any `--fail-level`.
- When a playbook loads, its conditions are compiled and every
  `results.<analyzer>.<field>` they read is checked against that analyzer's
  output schema: a misspelt field stops the load. A comprehension variable is
  checked against the items of its list: in
  `results.cve.vulnerabilities.exists(v, v.FixStat == "wont-fix")`, `FixStat`
  stops the load.

Besides CEL's built-ins (`size`, `in`, `exists`, `all`, `matches`,
`contains`, `startsWith`…), regis adds these functions:

| Function                     | Description                                                                                         |
| :--------------------------- | :-------------------------------------------------------------------------------------------------- |
| `days_until(date)`           | Days from today (UTC) to an ISO date; an `error` for anything else.                                 |
| `is_true(v)`                 | `true` if the value is a truthy string (`true`/`1`/`yes`/`on`, case-insensitive) or boolean `true`. |
| `is_false(v)`                | `true` if the value is a falsy string (`false`/`0`/`no`/`off`) or boolean `false`.                  |
| `is_url(v)`                  | `true` if the value is a well-formed `http`/`https` URL.                                            |
| `is_empty(v)`                | `true` if the value is null, empty, or whitespace-only.                                             |
| `is_set(v)`                  | `true` if the value is present and non-empty (complement of `is_empty`).                            |

> [!NOTE]
> regis evaluates CEL with `cel-python`, which refuses to compare an int with a
> double for equality (`1 == 1.0` is an `error`). Ordering works (`6.2 >= 5`).

### String interpolation

Pass and fail messages support `${path.to.var}` interpolation against the same
evaluation context. Use `results.*` for metrics and `criterion.params.*` for the
bound criterion's options:

```yaml
messages:
  pass: "Image is ${results.freshness.age_days} days old — within the ${criterion.params.max_days}-day limit."
  fail: "Image is ${results.freshness.age_days} days old (limit: ${criterion.params.max_days})."
```

### Incomplete rules

If the evaluation context is missing data that a condition accesses (for example,
an analyzer did not run, failed or timed out), the rule is marked
**`incomplete`** rather than `failed`, so the report tells "regis could not
check" apart from "the image breaks the rule".

An incomplete rule never passes: it is `passed: false`, whatever its condition
returned. A negated condition such as `license-blocklist` ("no license from the
blocklist") is true on an absent value, so without this an analyzer that failed
would let the rule through. An incomplete rule therefore lowers the score and
trips `--fail` at its level, like a failed one. Its message is neither the
`pass` nor the `fail` message, which would claim a result: it reads
`Not evaluated: missing <keys>.`, naming the data the condition could not read.

## Evaluating rules from the CLI

```bash
# Evaluate a report against the default playbook rules
regis rules evaluate report.json

# Use a custom playbook
regis rules evaluate report.json --rules playbook.yaml

# Export results as JSON
regis rules evaluate report.json -o rules_report.json
```

### Blocking CI/CD pipelines

Use `--fail` to exit with a non-zero code when rules breach a given severity
threshold:

```bash
# Fail the pipeline if any CRITICAL rule is breached
regis rules evaluate report.json --fail

# Fail on WARNING or above
regis rules evaluate report.json --fail --fail-level warning
```
