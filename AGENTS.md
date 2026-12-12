<!-- ontrack:begin -->
## Project instructions (ontrack)

When asked to review, rule on or supersede an ADR, run `npx -p @trivoallan/ontrack ontrack review [adr]` and follow its output. When asked to record a new decision, run `npx -p @trivoallan/ontrack ontrack decide` and follow its output. Before pushing, run `npx -p @trivoallan/ontrack ontrack check` and fix what it reports.

### Forge and continuous integration (local/SDR-0010-forge-and-ci)

```yaml
forge:
  vendor: github
  gate: bloquante
```

### Delivery (local/SDR-0011-delivery)

```yaml
hosting:
  offer: caas
delivery:
  environments:
    - name: ghcr.io
      trigger: tag
  release_tool: release-please
  registry: ghcr.io
```

### Record architecture decisions (ontrack-engineering/ADR-0001-record-architecture-decisions)

```yaml
record-architecture-decisions:
  format: nygard
```

### Localization (ontrack-engineering/ADR-0002-localization)

```yaml
localization:
  language:
    default: english
    documentation:
    commits: french
    code:
    comments:
```

- Write documentation, commit messages, code and comments in the language the matching `localization.language` key rules (`localization.language.default` when that key is empty) from the first draft, and never write English first to translate it.

### Software architecture (ontrack-engineering/ADR-0003-architecture)

```yaml
architecture:
  pattern: hexagonal
```

### Languages (ontrack-engineering/ADR-0004-languages)

```yaml
languages:
  main:
    name: Python
```

### Validation (ontrack-engineering/ADR-0005-validation)

```yaml
validation:
  boundary: jsonschema
  data_files: json-schema
```

### Commits (ontrack-engineering/ADR-0006-commits)

```yaml
commits:
  scopes: [cli, playbook, schema, registry, analyzer, analyzer/cve, analyzer/secrets, analyzer/sbom, analyzer/hadolint, analyzer/dockle, analyzer/skopeo, analyzer/freshness, analyzer/size, analyzer/popularity, analyzer/endoflife, analyzer/scorecarddev, analyzer/provenance, report, templates, ci, deps, docs]
  tool: none
```

### Tests (ontrack-engineering/ADR-0007-tests)

```yaml
tests:
  coverage_target: 90
```

### Documentation (ontrack-engineering/ADR-0008-documentation)

```yaml
docs:
  tool: none
  root: docs/
  audience: public
```

### Branching (ontrack-engineering/ADR-0009-branching)

```yaml
branching:
  model: github-flow
  merge: squash
  prefixes: [feat, fix, chore, docs, ci]
```

### Work tracking (ontrack-engineering/ADR-0014-work-tracking)

```yaml
tracking:
  tool: github-issues
  project: SNCFdevelopers/regis
```

### Changes (ontrack-engineering/ADR-0016-changes)

```yaml
changes:
  framework: openspec
  schema: spec-driven-with-adr
```

### Review and merge (ontrack-engineering/ADR-0022-review-and-merge)

```yaml
review:
  by: maintainer
  approvals: 0
```

- Open a pull request ready for review, not as a draft, say when its checks are green, and never approve a pull request, yours or another's, under any account.
- When `review.by` is `maintainer`, merge nothing, even when asked to, not with `gh pr merge`, not with `--auto`, not through the API, not by pushing to the default branch, and give the maintainer the merge command instead.
- When `review.by` is `peer`, merge only once GitHub accepts the merge, never by working around the ruleset; when it is `agent`, merge once the checks are green.

### License (ontrack-engineering/ADR-0023-license)

```yaml
license:
  spdx: Apache-2.0
```

### Code scanning (ontrack-engineering/ADR-0024-code-scanning)

```yaml
code_scanning:
  tool: codeql
  fail_on: high
```

- Never turn a failing code scan green by silencing it: no dismissed alert, no excluded path, no removed query or rule, no lower `code_scanning.fail_on`. Fix the code, tests included. When the finding is a false positive, propose the exclusion with its reason, in a pull request of its own, and leave it to a person to dismiss or merge, whatever `review.by` says.

### Tools outside the package manager (ontrack-engineering/ADR-0025-tools)

```yaml
tools:
  manager: mise
```

### Agent identity (ontrack-engineering/ADR-0026-agent-identity)

```yaml
agent:
  identity: maintainer
```

### Not yet decided

- Architecture documentation (ontrack-engineering/ADR-0010-architecture-documentation)
- Forge and continuous integration (ontrack-engineering/ADR-0011-forge-and-ci)
- Delivery (ontrack-engineering/ADR-0012-delivery)
- Secrets (ontrack-engineering/ADR-0015-secrets)
- Agent tooling (ontrack-engineering/ADR-0017-agent-tooling)
- Dependencies (ontrack-engineering/ADR-0018-dependencies)
- Vulnerabilities (ontrack-engineering/ADR-0019-vulnerabilities)
- Adding a dependency (ontrack-engineering/ADR-0020-adding-dependencies)
- Build provenance (ontrack-engineering/ADR-0021-build-provenance)
- Writing (ontrack-engineering/ADR-0028-writing)

<!-- ontrack:end -->
