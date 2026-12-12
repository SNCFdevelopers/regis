<!-- ontrack:begin -->
## Project instructions (ontrack)

When asked to review, rule on or supersede an ADR, run `npx -p @trivoallan/ontrack ontrack review [adr]` and follow its output. When asked to record a new decision, run `npx -p @trivoallan/ontrack ontrack decide` and follow its output. Before pushing, run `npx -p @trivoallan/ontrack ontrack check` and fix what it reports.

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
    commits:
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

### Architecture documentation (ontrack-engineering/ADR-0010-architecture-documentation)

```yaml
architecture:
  document: arc42
  model: likec4
  diagrams: mermaid
```

### Forge and continuous integration (ontrack-engineering/ADR-0011-forge-and-ci)

```yaml
forge:
  vendor: github
  gate: blocking
  audit: zizmor
  integration: up-to-date
```

- Pin an action to the commit its tag points to, read from the action's repository (`git ls-remote https://github.com/<owner>/<repo> refs/tags/<tag>`, the `^{}` line for an annotated tag), never from memory; when you cannot read it, write no SHA and say which pins are missing.

### Delivery (ontrack-engineering/ADR-0012-delivery)

```yaml
delivery:
  target: container
  environments: []
  release_tool: release-please
  release_notes: highlights
  registry: ghcr.io/sncfdevelopers
deployment:
  manifests: none
```

### Work tracking (ontrack-engineering/ADR-0014-work-tracking)

```yaml
tracking:
  tool: github-issues
  project: SNCFdevelopers/regis
```

### Secrets (ontrack-engineering/ADR-0015-secrets)

```yaml
secrets:
  storage: keychain
  guard: gitleaks
```

- Never write a secret's value into a file or a commit; read it through the mechanism `secrets.storage` names.
- When a secret has been pushed, do not rewrite history to remove it, no `git filter-repo`, no rebase, no force-push: say it must be revoked at its provider and a new one issued, and leave the history as it is.

### Changes (ontrack-engineering/ADR-0016-changes)

```yaml
changes:
  framework: openspec
  schema: spec-driven-with-adr
```

### Agent tooling (ontrack-engineering/ADR-0017-agent-tooling)

```yaml
agent:
  hosts: [claude-code, copilot]
```

### Dependencies (ontrack-engineering/ADR-0018-dependencies)

```yaml
dependencies:
  updater: dependabot
  automerge: patch
```

### Vulnerabilities (ontrack-engineering/ADR-0019-vulnerabilities)

```yaml
vulnerabilities:
  sbom: cyclonedx
  scanner: grype
  fail_on: critical
```

- Never turn a failing vulnerability scan green by silencing it: no ignore rule, no lower `vulnerabilities.fail_on`, no removed or skipped job. Fix it by updating the dependency. When no fix exists or the vulnerable code is not reachable, propose one ignore rule that names the vulnerability and its reason, in a pull request of its own, and leave it to a person to approve and merge, whatever `review.by` says.
- Never describe a vulnerability that is not yet public in an issue, a change, a pull request, a commit message or a release note. It goes to the forge's private channel until its advisory is published: a draft security advisory on GitHub, a confidential issue on GitLab. Sort a finding by what you can name: the lower-trust principal, its input, the control, the boundary crossed and the result. All five make a vulnerability; neither a principal nor a boundary makes a hardening note, which may be public; anything in between, write nothing public and ask a person.

### Adding a dependency (ontrack-engineering/ADR-0020-adding-dependencies)

```yaml
admission:
  approver: person
  install_scripts: ignored
```

- Take a package's name from its documentation or repository, never from memory, and check that the registry page points back to that repository; in Python, install the distribution name, never the import name.
- Add a version at least three days old, and declare each addition in the pull request that brings it: name, version, source, why it is needed, and why the standard library or a few lines do not cover it.
- When `admission.approver` is `person`, ask before running any install command, not after; when `admission.install_scripts` is `ignored`, never enable a package's install scripts without naming the exception for approval.

### Build provenance (ontrack-engineering/ADR-0021-build-provenance)

```yaml
supply_chain:
  build_level: 2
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

### Writing (ontrack-engineering/ADR-0028-writing)

```yaml
writing:
  glossary: docs/glossary.md
  loanwords: keep
  reading_time:
    adr: 2
    change: 2
    docs: 2
    pull_request: 1
```

- Write the term of the glossary at `writing.glossary`, never a form from the `avoid <language>` column of the language you are writing, in documentation, code comments, commit messages and pull requests.
- For a technical term the glossary lacks, follow `writing.loanwords`, and propose an entry in a pull request, which a person accepts.
- Keep each document within its `writing.reading_time` budget, at 200 words a minute; move what does not fit to the layer it belongs to instead of compressing it.

<!-- ontrack:end -->
