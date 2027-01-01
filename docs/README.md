# regis documentation

**Container Security & Policy-as-Code Orchestration.**
Analyze container images, enforce compliance policies, and generate interactive security reports — all from a single CLI.

[Get Started →](./usage/getting-started.md)&nbsp;&nbsp;·&nbsp;&nbsp;[Default playbook →](../regis/playbooks/default/playbook.yaml)

## Contents

- **Usage**: [Getting Started](./usage/getting-started.md) · [Image Analysis](./usage/analyze-image.md) · [Advanced Configuration](./usage/configuration.md) · [Playbook customisation](./usage/custom-playbook.md) · [Playbooks from a registry](./usage/playbooks-from-a-registry.md) · [Publish a playbook](./usage/publish-a-playbook.md) ([from CI](./usage/publish-a-playbook-from-ci.md)) · [Registry Authentication](./usage/registries.md) · [External documents](./usage/external-documents.md) · [Managing Analyzer Tools](./usage/tools-management.md) · [Traces](./usage/telemetry.md) · [Troubleshooting](./usage/troubleshooting.md) · Integrations: [GitHub](./usage/integrations/github.md), [GitLab](./usage/integrations/gitlab.md)
- **Concepts**: [Introduction](./concepts/introduction.md) · [Analyzers](./concepts/analyzers.md) · [Playbooks](./concepts/playbooks.md) · [Rules and criteria](./concepts/rules.md) · [Scoring & Metrics](./concepts/scoring.md) · [Reports](./concepts/reports.md)
- **Reference**: [CLI](./reference/cli.md) · [Analyzers](./reference/analyzers/index.md) · [Rules](./reference/rules/README.md) · [Default playbook](./reference/playbooks/default/index.md) · [Playbook Versioning](./reference/playbook-versioning.md) · Schemas: [analyzer](./reference/schemas/analyzer/), [meta](./reference/schemas/meta/), [playbook](./reference/schemas/playbook/), [report](./reference/schemas/report/)
- **Upgrade guides**: [apiVersion/kind playbook format](./upgrade/playbook-schema-v1.md) · [`rule` to `criterion`](./upgrade/rule-to-criterion.md) · [Implicit default-rule inheritance](./upgrade/implicit-defaults-removal.md) · [Report metadata namespace](./upgrade/report-metadata-namespace.md) · [Metadata validation](./upgrade/metadata-validation-enforcement.md) · [Rule explanation fields](./upgrade/rule-explanation-fields.md) · [Analyzer selection by the playbook](./upgrade/playbook-driven-analyzer-selection.md) · [Result producers](./upgrade/result-producers.md) · [Conditions in CEL](./upgrade/conditions-in-cel.md) · [CVE filters in CEL](./upgrade/cve-filters-in-cel.md) · [One judgment on every path](./upgrade/one-judgment.md) · [Every verdict in `playbooks`](./upgrade/verdicts-in-playbooks.md) · [Conclusion in the report](./upgrade/report-conclusion.md)

## Features

- **🔌 Pluggable Analyzers**: orchestrates grype, syft, trufflehog, regctl, Hadolint, Dockle and more via a unified plugin system. Run all analyzers in parallel in a single command.
- **📋 Policy-as-Code Playbooks**: define compliance and security rules in YAML with CEL conditions. Enforce image age, CVE thresholds, allowed registries, and more — no code required.
- **📊 Interactive HTML Reports**: rich, navigable dashboards with drill-down views per analyzer, generated alongside machine-readable JSON for automation.
- **🏗️ Multi-arch Support**: inspect any OCI-compliant registry across all architectures and platforms. Supports Docker Hub, GHCR, ECR, and private registries.
- **⚙️ CI/CD Native**: first-class GitHub Actions and GitLab CI integration. Attach HTML reports as artifacts and annotate PRs with policy results.
- **⚖️ License Compliance**: detect copyleft licenses (GPL, AGPL, LGPL…) across all SBOM components. Block non-compliant images before they reach production.

## Report Preview

### Dashboard

![Dashboard Overview](../.github/assets/report-overview.png)

### Compliance

![Compliance Analysis](../.github/assets/report-compliance.png)

### Security

![Vulnerability & Security](../.github/assets/report-security.png)

### Supply Chain

![Supply Chain & Quality](../.github/assets/report-supply-chain.png)

### Best Practices

![Best Practices](../.github/assets/report-best-practices.png)

### Insights

![Insights & Lifecycle](../.github/assets/report-insights.png)

### Technical

![Technical Details](../.github/assets/report-technical-details.png)

## Architecture

- [Architecture overview (arc42)](architecture/arc42/README.md): goals, stakeholders and the decision log.
- [Architecture decision records](adr/): one file per decision, with its verdict.
- [Glossary](glossary.md): the terms the documentation, code and commits use.
