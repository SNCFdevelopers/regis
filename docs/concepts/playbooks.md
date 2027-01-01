# Playbooks

Playbooks are the core of the `regis` evaluation engine. They define the security and compliance rules that the tool evaluates against container image metadata.

## Purpose

A playbook serves two primary functions:

1.  **Policy Enforcement**: It defines a set of rules that an image must pass to be considered compliant.
2.  **Report Structuring**: It controls what badges, tiers, and links appear in the generated report.

By using playbooks, you can decouple the raw data extraction (performed by analyzers like OCI or CVE) from the business logic used to evaluate that data. This allows you to apply different compliance standards to different environments or projects without changing the underlying analysis code.

## Playbook format

Playbooks use a Kubernetes-style resource envelope. Every `playbook.yaml` must declare these four top-level keys:

| Field        | Required | Description                                                           |
| ------------ | -------- | --------------------------------------------------------------------- |
| `apiVersion` | yes      | Must be `regis.io/v1alpha1`.                                          |
| `kind`       | yes      | Must be `Playbook`.                                                   |
| `metadata`   | yes      | Identity and version of this playbook (see below).                    |
| `spec`       | yes      | Rules, tiers, badges, presentation directives, and links (see below). |

### `metadata` fields

| Field                                          | Required | Description                                                                              |
| ---------------------------------------------- | -------- | ---------------------------------------------------------------------------------------- |
| `metadata.name`                                | yes      | Machine identifier — RFC 1123 DNS label (lowercase alphanumerics and `-`, max 63 chars). |
| `metadata.title`                               | no       | Human-readable display name shown in reports.                                            |
| `metadata.description`                         | no       | Human-readable description of what this playbook evaluates.                              |
| `metadata.labels["app.kubernetes.io/version"]` | yes      | SemVer of your playbook bundle (e.g. `"1.0.0"`). Bump when you change rules.             |
| `metadata.annotations`                         | no       | Free-form non-identifying metadata (arbitrary string key/value pairs).                   |

### `spec` fields

| Field               | Required | Description                                                                                                                                     |
| ------------------- | -------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `spec.tiers`        | no       | Compliance tiers, and which of them accept an image.                                                                                            |
| `spec.rules`        | no       | Rules: bindings of a criterion (provider + criterion slug + options).                                                                           |
| `spec.badges`       | no       | Dynamic status badges displayed in the report header.                                                                                           |
| `spec.presentation` | no       | Platform-neutral presentation directives (badge labels, checklists, templates) consumed by integrations (e.g. GitLab MR, GitHub PR, Backstage). |
| `spec.links`        | no       | Custom action links displayed in the report.                                                                                                    |

### Field mapping from the legacy format

If you have an existing playbook that uses the old flat format, run:

```bash
regis playbook upgrade path/to/playbook.yaml
```

The mapping is:

| Legacy field                 | New location                                   |
| ---------------------------- | ---------------------------------------------- |
| `schemaVersion`              | replaced by `apiVersion`                       |
| `version`                    | `metadata.labels["app.kubernetes.io/version"]` |
| `name`                       | `metadata.title`                               |
| `slug`                       | `metadata.name`                                |
| `description`                | `metadata.description`                         |
| `tiers`                      | `spec.tiers`                                   |
| `rules`                      | `spec.rules`                                   |
| `badges`                     | `spec.badges`                                  |
| `integrations`               | `spec.presentation`                            |
| `links`                      | `spec.links`                                   |
| `pages`/`sections`/`sidebar` | removed (not used by the report viewer)        |

## Core Concepts

The following concepts are central to understanding and creating playbooks. For a complete technical reference of all available attributes, refer to the [Playbook Schema Reference](../reference/schemas/playbook/playbook.schema.md).

### Tiers

Playbooks can define **Tiers** to categorize the overall quality of an image based on the compliance score. Each tier is defined by a name, a condition, and an optional `icon`.

```yaml
spec:
  tiers:
    - name: Gold
      icon: "🥇" # optional display icon (emoji)
      condition: rules_summary.score > 90
    - name: Silver
      icon: "🥈"
      condition: rules_summary.score > 70
    - name: Bronze
      icon: "🥉"
      condition: rules_summary.score > 50
```

The evaluator checks tiers in the order they are defined. The first tier whose condition evaluates to truthy is assigned to the report. The `icon` is surfaced in the analyze verdict block and reports; a tier without an `icon` renders with a neutral marker.

### Conclusion

A tier name means something only to those who know the playbook. Mark the tiers that accept an
image with `accepts: true`, and the report says whether the image is accepted:

```yaml
spec:
  tiers:
    - name: Rejected
      condition: '!rules["cve-critical"].passed'
    - name: Production
      accepts: true
      condition: rules_summary.score > 90
    - name: To fix
      condition: "true"
```

Each entry of `playbooks` in the report then carries a `conclusion`:

| `conclusion`   | When                                                                                                                                                                                     |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `accepted`     | The evaluation is complete and the tier reached is marked `accepts: true`.                                                                                                               |
| `refused`      | The evaluation is complete and the image reaches another tier, or none. Also when a `critical` rule failed and the tier reached does not accept, even if the evaluation is not complete. |
| `inconclusive` | Otherwise, the evaluation is not complete: a `critical` rule is `incomplete`, a rule of any level is in `error`, or the condition of a tier tried before the one reached could not be computed.     |
| absent         | The playbook marks no tier. The report does not say whether the image is accepted: do not read it as accepted, nor deduce the answer from the tier name. |

- An `incomplete` rule below `critical` does not prevent a conclusion. It lowers the score, as
  a failed rule does. Give a rule the level `critical` when its data must be there.
- A failed `critical` rule does not refuse the image by itself: the tier conditions decide. Put
  a tier that catches it first, as `Rejected` above.
- The built-in playbook marks no tier: which images to accept is your policy.
- The conclusion does not change the exit code. `--fail` still follows the rules.

### Badges

**Badges** provide high-level visual status indicators in the report header. They are dynamic and support variable interpolation using the `${var.path}` syntax.

```yaml
spec:
  badges:
    - slug: score
      scope: Score
      value: "${rules_summary.score}"
      class: information
    - slug: freshness
      scope: Freshness
      condition: rules["freshness-age"].passed
      class: success
```

| Field       | Description                                                                                                                 |
| :---------- | :-------------------------------------------------------------------------------------------------------------------------- |
| `slug`      | A unique machine-readable identifier for the badge (used for lookups and integrations).                                     |
| `scope`     | The primary label for the badge (e.g., "Score", "CVE").                                                                     |
| `value`     | The value to display. Can use `${}` interpolation to reference report data.                                                 |
| `condition` | A CEL expression. If provided, the badge is only displayed when the condition is true.                                      |
| `class`     | The visual style/color of the badge. Supported: `success` (green), `warning` (yellow), `error` (red), `information` (blue). |

## Evaluation Mechanism

`regis` uses two powerful technologies to evaluate and present data in playbooks.

### CEL conditions

Tier, badge, link, checklist and template conditions are written in [CEL](https://cel.dev) (Common Expression Language), as a plain string. regis compiles every condition when it loads the playbook: a syntax error, or a `results.<analyzer>.<field>` path that the analyzer's output schema does not declare, refuses the playbook.

To check that an image has no critical vulnerabilities:

```cel
results.cve.critical_count == 0
```

To check the overall rules score:

```cel
rules_summary.score >= 90
```

Commonly used constructs:

- `==`, `!=`, `<`, `<=`, `>`, `>=`: comparisons. CEL does not compare an integer with a double: write `90.0` when the field is a double.
- `&&`, `||`, `!`: logical combinations.
- `x in list`, `"key" in map`: membership.
- `has(a.b)`: true when the field `b` is present. Use it for optional data such as metadata.
- `list.all(x, ...)`, `list.exists(x, ...)`, `size(list)`: list checks.
- `rules["cve-critical"].passed`: the outcome of an evaluated rule, by slug.

A condition that reads data that is not there (an analyzer that did not run, a missing field) is **incomplete**, never true. A condition that fails for another reason (a type mismatch, a result that is not a boolean) is a playbook error. See [CEL conditions](rules.md#cel-conditions) for the functions regis adds.

### Template Interpolation (Jinja2)

While CEL handles the evaluation "truth," `regis` uses **Jinja2** for dynamic data interpolation within the report. You can use Jinja2 expressions within widgets to format values or calculate percentages directly from the analysis context.

Templates render in Jinja2's immutable sandbox: they can read the context, format it
and call filters, but cannot reach Python internals (`__class__`, `__globals__`…) or
mutate the data they render. Link URLs written with single-brace `{key.path}` placeholders
walk the report's keys only, never Python attributes. For the same reason a playbook is only
fetched over `https://`; a plain `http://` URL is refused.

For example, to display the overall compliance score in a widget, you might use:

```yaml
- label: Overall Compliance
  value: "{{ playbooks.0.score }}%"
- label: Mandatory Checks
  value: "{{ playbooks.0.score }}%"
```

## Presentation Directives

`spec.presentation` defines platform-neutral directives that consuming integrations (GitLab MR, GitHub PR, Backstage, etc.) can render. The playbook engine evaluates these directives once and exposes the results in the report; each integration then decides how to surface them.

### Badge Labels

The `badge_labels` list specifies which badge slugs integrations should surface as status labels. Each slug must match a badge defined in `spec.badges`.

```yaml
spec:
  presentation:
    badge_labels:
      - score
      - freshness
      - cve-critical
```

Integrations use this list to keep their label surface (e.g. GitLab MR labels, GitHub PR labels) in sync with the badge values shown in the HTML report.

### Checklists

The `checklists` list adds configurable verification checklists to integration surfaces (e.g. the Merge Request or Pull Request description). Each checklist lets you define manual steps that reviewers must tick off before approving.

Each checklist can have a `title` and a list of `items`. Each item has a mandatory `label` and two optional conditions:

| Field      | Description                                                                                                                                                             |
| :--------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `show_if`  | A CEL expression. If provided, the item is only added to the checklist when the expression is true. Items referencing unavailable data are excluded.                    |
| `check_if` | A CEL expression. If provided and true, the checkbox renders pre-checked (`- [x]`). Otherwise it renders unchecked (`- [ ]`).                                           |

```yaml
spec:
  presentation:
    checklists:
      - title: 📝 Security Review
        items:
          - label: Security review completed # <1>
          - label: No critical vulnerabilities found
            show_if: results.cve.critical_count == 0 # <2>
            check_if: results.cve.critical_count == 0 # <3>
      - title: 🚀 Compliance checks
        items:
          - label: Image from a trusted registry
            show_if: request.registry in ["docker.io", "quay.io", "ghcr.io"]
            check_if: request.registry in ["docker.io", "quay.io", "ghcr.io"]
```

(1) Unconditional item — always included, always unchecked.
(2) `show_if` — only included when `critical_count` equals 0.
(3) `check_if` — if included, renders pre-checked when `critical_count` is 0.

> [!TIP]
> You can use `show_if` and `check_if` independently. For example, an item may always be shown (`no show_if`) but pre-checked only when a condition passes.

The engine exposes the resolved checklists as `checklists` (a list of `{title, items: [{label, checked}]}` objects) in the playbook evaluation result. Each integration converts this list to its native format — for example, a GitLab CI job appends them as Markdown checklists to the MR description.

### Templates

The `templates` list lets you define Cookiecutter templates that integrations can render into their target branch or workspace. This is useful for automatically generating boilerplate code, security compliance files, or evidence reports based on the analysis results.

Each item must have a `url` and an optional `condition`:

| Field       | Description                                                                                                                                              |
| :---------- | :------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `url`       | The HTTP URL or local path to a Cookiecutter template folder or repository.                                                                              |
| `directory` | If `url` points to an overarching Git repository containing multiple environments, this specifies the subdirectory containing the Cookiecutter template. |
| `condition` | A CEL expression. If provided, the template is only evaluated and generated when the condition is true.                                                  |

```yaml
spec:
  presentation:
    templates:
      - url: "https://github.com/my-org/security-evidence-template"
        directory: "templates/my-evidence" # optional
        condition: results.cve.critical_count > 0
```

> [!IMPORTANT]
> regis never runs Cookiecutter hooks (`hooks/pre_gen_project.py`, `hooks/post_gen_project.py`): a playbook can come from a registry, and it must not run code on the machine that renders it. A template named by a remote `url` (git URL, `gh:`/`gl:`/`bb:` shorthand, or a `.zip` over the network) is skipped with a warning unless you pass `--allow-remote-templates` (or set `REGIS_ALLOW_REMOTE_TEMPLATES=1`) to `analyze` or `evaluate`, because Cookiecutter renders its files outside any sandbox. Templates shipped in a package (`package:`) and local paths always render.

> [!WARNING]
> Because Cookiecutter ignores extra context variables that aren't defined in the template, your template's `cookiecutter.json` **must** include a `"regis"` property (even if it's just an empty object) to receive the analysis context:
>
> ```json
> {
>   "regis": {}
> }
> ```

During evaluation, templates whose condition passes are aggregated and exposed as `templates` in the playbook result. Each integration then executes these templates with the full analysis context (e.g., `cookiecutter.regis.score`) and writes the generated files to the appropriate location.

## Bundle Structure

A playbook is a **directory** (bundle) rather than a single file. The bundle uses fixed filenames by convention:

```text
my-playbook/
├── playbook.yaml        # apiVersion/kind/metadata/spec envelope
├── meta.schema.json     # JSON Schema for --meta validation
└── README.md
```

You can pass a bundle directory anywhere a playbook path is accepted:

```bash
regis analyze myimage:latest --playbook ./my-playbook/
```

A bundle is also what you publish to a registry and load as `oci://…`: see [Playbooks from a registry](../usage/playbooks-from-a-registry.md).

Legacy single-file playbooks using the old `schemaVersion`/`name` format are automatically upgraded on load. To migrate permanently, run:

```bash
regis playbook upgrade path/to/playbook.yaml
```

---

## Metadata

Playbooks can declare required and optional metadata fields that must be supplied by the project using `--meta KEY=VALUE` flags. Typical use cases: internal project identifiers, security validation document URLs, or compliance ticket references.

### Well-known fields

Regis ships with a base schema defining standard CI metadata fields:

| Field         | Type                     | Description           |
| ------------- | ------------------------ | --------------------- |
| `ci.platform` | `"github"` \| `"gitlab"` | CI platform           |
| `ci.job.id`   | `string`                 | CI job identifier     |
| `ci.job.url`  | `string` (URI)           | URL to the CI job run |
| `upstream`    | `string`                 | Upstream repository of a mirrored image, e.g. `docker.io/library/redis` (see [Mirrored images](#mirrored-images)) |

These fields are always recognized — no schema required to use them.

### Analyzer inputs

Some analyzers guess what the image does not say. An analyzer that accepts a correction declares
its fields under `analyzers.<analyzer>`, in a schema it ships (`meta_schema_file`). Regis
validates them like the well-known fields, always:

| Field                         | Type     | Description                                                        |
| ----------------------------- | -------- | ------------------------------------------------------------------ |
| `analyzers.endoflife.product` | `string` | endoflife.date product slug, e.g. `nodejs`                         |
| `analyzers.endoflife.version` | `string` | Release cycle matched against the product's cycles, e.g. `22`      |

The operator can also declare them in an in-toto attestation attached to the image digest, of
predicate type `https://regis.dev/predicate/declarations/v1` (knock emits it at admission):

```json
{"analyzers": {"endoflife": {"product": "nodejs"}}, "attested_at": "2026-12-18T13:05:25+00:00"}
```

The predicate's contract is the published schema
[`declarations-v1`](../reference/schemas/predicate/declarations-v1.schema.md): `analyzers` and
`attested_at` are both required, and `attested_at` carries a UTC offset. A predicate that does
not match is ignored and listed in `declaration_gaps`.

Regis trusts it only when cosign verifies it for a signer you configure:

- keyless: `REGIS_DECLARATIONS_ISSUER` and either `REGIS_DECLARATIONS_IDENTITY` (exact) or
  `REGIS_DECLARATIONS_IDENTITY_REGEXP`;
- a key, such as a Vault Transit key: its PEM public key in `REGIS_DECLARATIONS_PUBLIC_KEYS`,
  separated like `PATH`. These keys are kept apart from `REGIS_COSIGN_PUBLIC_KEYS`, so a key
  trusted to sign images cannot declare for the operator. The transparency log is checked
  unless `REGIS_COSIGN_KEY_IGNORE_TLOG` is set, as for image signatures.

Without a signer, no attestation is read. The latest `attested_at` wins, and
`"analyzers": {}` withdraws earlier declarations. A signer that cannot be checked is listed in
`declaration_gaps`, and the others are still tried.

The image can declare the same fields under `io.regis.<analyzer>.<field>`, as a manifest
annotation or a config label. Both are the producer's word: a producer can write annotations, and
a copy by digest keeps them (ADR local/0023). `--meta` wins, then the attestation, the annotation,
the label, and last the guess. The analyzer reports where each value comes from
(`product_source`: `meta`, `attestation`, `annotation`, `label` or `guess`). The image can lie:
[`product-not-self-declared`](../reference/rules/endoflife/product-not-self-declared.md) and
[`version-not-self-declared`](../reference/rules/endoflife/version-not-self-declared.md)
flag a value the image named itself.

```bash
regis analyze ghcr.io/acme/api:2.4.1 \
  --meta analyzers.endoflife.product=nodejs --meta analyzers.endoflife.version=22
```

### Mirrored images

Most images judged in a registry pipeline are copies: an importer pulls them from Docker Hub and
pushes them to an internal registry. The artifact analyzers (`cve`, `sbom`, `secrets`, …) are
right to read the copy. The project analyzers judge the upstream project instead:

- `popularity` asks Docker Hub about the upstream repository, and reports nothing for an
  upstream on another registry;
- `freshness` compares the analyzed tag with the upstream `latest`;
- `versioning` classifies the tags the upstream lists, not the subset the importer copied.
- `endoflife`, when no product is declared, guesses it from the upstream repository name before
  the analyzed one (`product_source: upstream`).

Regis never guesses the upstream and never takes it from the image. It reads, in this order:

1. `--meta upstream=docker.io/library/redis`;
2. the source in knock's lineage attestation on the analyzed digest. knock signs a rebuild as a
   SLSA provenance (`https://slsa.dev/provenance/v1`) of build type
   `https://knock.dev/buildtypes/transform/v1`, whose `resolvedDependencies` entry named `source`
   is the upstream, and a copy in SLSA Dependency Ingestion Provenance (`https://slsa.dev/dependency/v1`, a
   working draft), whose `upstream` (`registry` and `name`) is the upstream. Regis reads both, takes the latest, and ignores a provenance of another build type.
   It trusts them for the same signers as the declarations attestation above
   (`REGIS_DECLARATIONS_*`).

Without either, these analyzers read the analyzed repository, as before. When they read an
upstream, their result says which one (`upstream`, `upstream_source`: `meta` or `attestation`,
`upstream_digest`), and `upstream_gaps` says why an attestation could not be read: also when one
is there but does not verify for any configured signer (another key or identity, or a trust root
that does not cover it: set `REGIS_COSIGN_TRUSTED_ROOT` for a private Sigstore), and, for
`freshness`, when the upstream `latest` could not be read.

The `--username`/`--password` of the analyzed registry are never sent to the upstream registry. It
gets only the credentials resolved for its own host, like any registry: `--auth docker.io=user:token`,
`DOCKER_HUB_USERNAME`/`DOCKER_HUB_PASSWORD`, or the Docker config. Without them it is read
anonymously, and Docker Hub answers `429` once a fleet passes its anonymous pull quota: `freshness`
then reports `upstream latest unreadable` in `upstream_gaps`.

Across a fleet, read the upstream through a pull-through cache instead, such as a Harbor
proxy-cache project. `REGIS_UPSTREAM_MIRRORS` maps an upstream registry to the cache that serves
it, comma separated:

```bash
REGIS_UPSTREAM_MIRRORS=docker.io=harbor.example/dockerhub,ghcr.io=harbor.example/ghcr
```

`docker.io/library/redis` is then read as `harbor.example/dockerhub/library/redis`, with the
credentials resolved for `harbor.example`. The result still names `docker.io/library/redis` as
the upstream. A malformed value stops the run. `popularity` is not concerned: it reads the Docker
Hub API, not the registry.

### Extending the schema

To declare project-specific required or optional fields, create a `meta.schema.json` inside the bundle that extends the well-known base via JSON Schema `allOf`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "allOf": [{ "$ref": "https://regis/schemas/meta/well-known.schema.json" }],
  "properties": {
    "PROJECT_ID": {
      "type": "string",
      "description": "Internal project identifier"
    },
    "SEC_DOC_URL": {
      "type": "string",
      "format": "uri",
      "description": "Link to security validation document"
    }
  },
  "required": ["PROJECT_ID"]
}
```

Missing required fields make the `metadata` analyzer report a validation failure, and `regis analyze` exits with code `3` — see [Consequences of an invalid field](#consequences-of-an-invalid-field). Optional fields that are not provided are recorded as `{"valid": true}` and do not fail the analysis.

### Supplying a schema outside a bundle

A schema does not have to live in a bundle. `--meta-schema` takes a path to a JSON Schema
file and can be repeated:

```bash
regis analyze myimage:latest \
  --playbook ./my-playbook/ \
  --meta-schema ./schemas/saisine.schema.json \
  -m SAISINE_URL=https://saisine.example/contester
```

Local paths only, JSON only. Every source in force stacks by `allOf`, in this order:

1. the well-known schema;
2. each `--playbook` bundle's `meta.schema.json`;
3. each `--meta-schema` path, in the order given.

A source can only **add** constraints. Passing your own schema cannot relax a requirement a
playbook declares, so a caller cannot disarm a playbook's regime.

The schemas actually loaded are recorded in the report under
`results.metadata.schema_sources`, so an auditor can tell which regime sealed a report — and
an empty list means no requirement was in force.

> [!WARNING]
> A `--playbook` passed as a **file** cannot carry a `meta.schema.json`; a bundle directory or an `oci://` playbook can. When you
> supply `--meta` and no schema can be loaded, regis warns on stderr and
> `schema_sources` stays empty. Use a bundle directory or `--meta-schema` to make a
> requirement enforceable.

A schema that cannot be read or parsed aborts the analysis with exit code `1`. A broken
regime is not an absent regime.

### Consequences of an invalid field

There are two ways to require a metadata field, and they are complementary rather than
interchangeable:

|                   | Schema `required`                        | Playbook rule over `metadata.*`     |
| ----------------- | ---------------------------------------- | ----------------------------------- |
| Meaning           | the call is malformed                    | the absence is part of the verdict  |
| Exit code         | **3**, whether or not `--fail` is passed | **1**, with `--fail`                |
| Recorded in       | `results.metadata.metadata_validation`   | `rules`, `tier`, badges, checklists |
| Degrades the tier | no                                       | yes                                 |

Exit code `3` is deliberately not gated on `--fail`: `--fail` governs the verdict on the
_image_, and a malformed invocation is not a verdict. That is what lets a caller tell
"image refused by the rules" from "call missing a required field" without parsing the
report. The report is always written before the exit, so the failing fields are available
in `results.metadata.metadata_validation`.

Exit `3` applies only when a schema beyond the well-known one is in force. With no such
source, a violation of the well-known schema is recorded in the report and warned about on
stderr, leaving the exit code unchanged.

For a hard governance gate, use **both**: `required` in the schema so a missing field stops
the pipeline, and a rule over `metadata.*` so the report itself states the requirement. See
[Using metadata in rules, badges, and checklists](#using-metadata-in-rules-badges-and-checklists).

### Advisory mode: `--meta-advisory`

The party that ships a `meta.schema.json` and the party whose pipeline pays for a violation are
not always the same — a governance team may publish the bundle while a caller only consumes it.
For that caller, `--meta-advisory` (or `REGIS_META_ADVISORY=1`) suspends the sanction **without
suspending the finding**:

```bash
regis analyze myimage:latest -p ./regime/ --meta-advisory -m PROJECT_ID=PROJ-42
# exit 0, and the report still says what is missing
```

What it changes and what it does not:

|                                        | Enforcing (default) | `--meta-advisory`                             |
| -------------------------------------- | ------------------- | --------------------------------------------- |
| Exit code on a violation               | `3`                 | `0`                                           |
| `results.metadata.valid`               | `false`             | `false` — unchanged                           |
| `results.metadata.metadata_validation` | names the fields    | names the fields — unchanged                  |
| `results.metadata.enforcement`         | `"enforcing"`       | `"advisory"`                                  |
| Warning on stderr                      | error, then exit    | warning, **not silenced by `--quiet`**        |
| A rule breach with `--fail`            | `1`                 | `1` — the advisory mode never covers the verdict |

The advisory mode is recorded in the report, not just in the command line, so a downstream
orchestrator reading a stored report sees that it was used and **can refuse it**:

```bash
jq -e '.results.metadata.enforcement == "enforcing"' report.json
```

Use it to cross a migration, or when you do not own the schema that constrains you — not as a
standing setting. That is why it leaves a trace.

### Supplying metadata

Pass metadata at analysis time using `--meta`:

```bash
regis analyze myimage:latest \
  --playbook ./my-playbook/ \
  -m PROJECT_ID=PROJ-42 \
  -m SEC_DOC_URL=https://jira.example.com/browse/SEC-99 \
  -m ci.platform=github
```

Metadata is stored in the report under the top-level `metadata` namespace, making it accessible in all rule conditions, badges, and template expressions (for example `metadata.ci.platform`).

### Deferred metadata (--rerun)

Metadata is often not available at analysis time — for example, the security validation document URL is only known after a parallel approval process completes. You can re-inject metadata without re-running the full image analysis:

```bash
# Day 1: full analysis (PROJECT_ID not yet known)
regis analyze myimage:latest --playbook ./my-playbook/

# Day N: once the project ID is confirmed
regis analyze --rerun metadata \
  --report ./reports/registry/repo/digest/ \
  -m PROJECT_ID=PROJ-42 \
  -m SEC_DOC_URL=https://jira.example.com/browse/SEC-99
```

The `--rerun` path updates `report.json` in place and replays the full playbook evaluation (rules → tiers → badges) against the patched data. It enforces the same schemas — pass the same `--playbook` and `--meta-schema` as the original run — and exits `3` the same way when a required field is still missing.

### Using metadata in rules, badges, and checklists

Metadata values are accessible under `metadata.*`. A key may be absent, so test it with `has()` first: reading an absent key makes the condition incomplete.

**Rule — require PROJECT_ID before granting a compliance tier:**

```yaml
spec:
  rules:
    - provider: metadata
      criterion: metadata
      slug: project-registered
      level: critical
      condition: has(metadata.PROJECT_ID) && metadata.PROJECT_ID != ""
      messages:
        pass: "Project ID provided: ${metadata.PROJECT_ID}"
        fail: "PROJECT_ID is required for compliance reporting"
```

**Badge — display the project ID:**

```yaml
spec:
  badges:
    - slug: project-id
      scope: Project
      value: "${metadata.PROJECT_ID}"
      condition: has(metadata.PROJECT_ID) && metadata.PROJECT_ID != ""
      class: information
```

**Presentation checklist — link to the security document:**

```yaml
spec:
  presentation:
    checklists:
      - title: 📋 Security Evidence
        items:
          - label: Security validation document submitted
            show_if: has(metadata.SEC_DOC_URL)
            check_if: has(metadata.SEC_DOC_URL) && is_url(metadata.SEC_DOC_URL)
          - label: "Review document: ${metadata.SEC_DOC_URL}"
            show_if: has(metadata.SEC_DOC_URL)
```

**Tier condition — gate Gold tier on CI platform:**

```yaml
spec:
  tiers:
    - name: Gold
      condition: >-
        rules_summary.score > 90 &&
        has(metadata.ci) && has(metadata.ci.platform) && metadata.ci.platform == "github"
```

---

## Creating a Custom Playbook

While you can write a playbook from scratch, the easiest way to start is by using the `bootstrap playbook` command. This creates a new directory with a pre-configured playbook template and all necessary files.

```bash
regis bootstrap playbook my-custom-playbook
```

This command will prompt you for basic information (name, slug, etc.) and generate a skeleton playbook that you can then customize with your own rules and scorecards. For more information, see the [Bootstrapping Reference](../reference/cli.md#bootstrap).

## Example Playbook

The following example shows a minimal valid playbook definition:

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/SNCFdevelopers/regis/main/regis/schemas/playbook/v1alpha1/playbook.schema.json
apiVersion: regis.io/v1alpha1
kind: Playbook
metadata:
  name: minimal
  title: Minimal Playbook
  labels:
    app.kubernetes.io/version: "1.0.0"
spec:
  tiers:
    - name: Gold
      condition: rules_summary.score > 90
    - name: Silver
      condition: rules_summary.score > 70
    - name: Bronze
      condition: rules_summary.score > 50
  rules:
    - provider: oci
      criterion: user-blacklist
      slug: no-root
      level: critical
      options:
        blacklist: [root, "0"]
```

> [!TIP]
> To see the full set of rules and report organization enforced by the tool out-of-the-box, check the [Default Playbook Reference](../reference/playbooks/default/index.md).

## Local Evaluation (Dry-run)

When developing custom playbooks, you can evaluate them against existing analysis results without re-running the full image analysis. This is faster and doesn't require registry access once you have a base `report.json`.

Use the `evaluate` subcommand:

```bash
# 1. Run a full analysis once to get the raw data
regis analyze nginx:latest -o report.json

# 2. Iterate on your playbook locally
regis evaluate report.json -p my-playbook.yaml --html
```

The `evaluate` command supports most of the reporting options found in `analyze`, including `--html` and `--output-dir`.
