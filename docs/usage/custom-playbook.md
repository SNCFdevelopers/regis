# Playbook customisation

Playbooks let you define your own security policies and customise the structure of your reports.
While the [Default Playbook](../reference/playbooks/default/index.md) covers many best practices,
you may want to create one tailored to your organisation's needs.

## Bootstrap a skeleton

The fastest way to start is to scaffold a minimal skeleton with the `bootstrap`
command, then edit it to match your policy:

```bash
regis bootstrap playbook my-security-policy
```

This creates a `my-security-policy/` directory with a `playbook.yaml` stub. The command prompts
you for:

- **Name**: The display name of your playbook (for example, "Corporate Security Policy").
- **Slug**: A short identifier used for file generation (for example, `corp-security`).

---

## Understand the playbook structure

A minimal playbook uses the Kubernetes-style envelope (`apiVersion`/`kind`/`metadata`/`spec`). Each rule binds a provider criterion by slug:

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/SNCFdevelopers/regis/main/regis/schemas/playbook/v1alpha1/playbook.schema.json
apiVersion: regis.io/v1alpha1
kind: Playbook
metadata:
  name: my-security-policy # machine id — RFC 1123 DNS label
  title: My Security Policy # display name
  labels:
    app.kubernetes.io/version: "1.0.0"

spec:
  tiers:
    - name: Gold
      accepts: true # an image that reaches this tier is accepted
      condition: rules_summary.score > 90
    - name: Silver
      condition: rules_summary.score > 70

  rules:
    - provider: cve
      criterion: cve-count
      slug: cve-critical
      level: critical
      options:
        level: critical
        max_count: 0

    - provider: hadolint
      criterion: severity-count
      slug: hadolint-errors
      level: warning
      options:
        level: error
        max_count: 0
```

Key concepts:

- **Rules** (under `spec.rules`): Each rule binds a provider criterion (`criterion:`) with a
  unique `slug`, a `level` that affects scoring, and provider-specific `options`.
- **Tiers** (under `spec.tiers`): Named compliance levels resolved from `rules_summary.score`
  using [CEL](https://cel.dev) conditions. Mark those that accept an image with `accepts: true`:
  the report then says whether the image is [accepted](../concepts/playbooks.md#conclusion).
- **Results path**: Raw analyser data is accessible via dot-notation
  (for example, `results.cve.critical_count`).

> [!TIP]
> To migrate an existing playbook from the old `schemaVersion`/`name` format, run
> `regis playbook upgrade path/to/playbook.yaml`. See the
> [upgrade guide](../upgrade/playbook-schema-v1.md) for details.

---

## Run your playbook

```bash
regis analyze nginx:latest --playbook my-policy/ --html
```

### Only the analyzers your playbook reads are run

With `--playbook`, `regis analyze` runs the analyzers your playbooks read, and leaves the
others out. The run is shorter, and the report holds only what the verdict rests on.

A playbook reads an analyzer when:

- an enabled rule names it as `provider`;
- a badge, tier, link, checklist or message refers to `results.<analyzer>`;
- `spec.analyzers` lists it.

Use `spec.analyzers` for a result that only a template shows:

```yaml
spec:
  analyzers: [size, popularity]
```

The progress output names the analyzers left out. To run exactly the analyzers you
choose, pass `--analyzer` for each one. Without `--playbook`, every analyzer runs.
If you used `--playbook` before this change, see the
[upgrade guide](../upgrade/playbook-driven-analyzer-selection.md).

## Iterate locally (dry-run)

Iterate on rules without re-analysing the image:

```bash
# 1. Save analysis results
regis analyze nginx:latest -o report.json

# 2. Re-evaluate against the saved report
regis evaluate report.json --playbook my-policy/ --html
```

> [!TIP]
> For the full list of available rule templates, providers, and advanced options (badges, GitLab
> checklists, inputs schema), see the
> [Playbook Schema Reference](../reference/schemas/playbook/playbook.schema.md) and the
> [Playbooks concept guide](../concepts/playbooks.md).
