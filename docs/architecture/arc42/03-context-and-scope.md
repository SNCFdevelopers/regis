# Context and Scope

The context is the [`context` view](../model/views/context.mmd) of the [LikeC4 model](../model/regis.c4). This page says what crosses the boundary; the model holds the elements and their links.

## Business context

| Partner | Gives regis | Gets from regis |
| --- | --- | --- |
| Platform security owner, CI operator | an image reference, a playbook, registry credentials | a verdict, a JSON report, Markdown and HTML reports |
| Security team | playbooks | a verdict that follows each rule change |
| Integrations: `regis-gitlab` (GitLab CI template), `regis-action` (GitHub Action), `regis-backstage` (Backstage plugin) | run regis or read its report | the report, versioned by `schemaVersion` |
| `uske`, `knock` | schedule runs, place admitted images | the verdict and exit code |

## Technical context

| External system | Channel | Used by |
| --- | --- | --- |
| OCI registries | HTTPS, Registry API v2, through `regctl` and an HTTP client; credentials go only to the registries they name | every analyzer |
| Vulnerability database (grype) | HTTPS download, checksum recorded in the report | `cve` |
| endoflife.date | HTTPS JSON API | `endoflife` |
| Docker Hub API | HTTPS | `popularity` |
| OpenSSF Scorecard API (`api.securityscorecards.dev`) | HTTPS | `scorecarddev` |
| Sigstore (Rekor, Fulcio) | through `cosign` | `provenance`, tool verification |
| GitHub releases or `REGIS_TOOLS_MIRROR` | HTTPS download, sha256-checked | lazy tool fetching (slim image) |

## The report contract

Integrations depend on the report, not on regis's code. The report carries `schemaVersion` (`REPORT_SCHEMA_VERSION`, today 6) and is described by `regis/schemas/report/report.schema.json`. Any breaking change to its structure raises `schemaVersion`, is announced in the pull request, and the integrations are warned. Integrations refuse or warn on a version they do not know; regis itself never gates on it.
