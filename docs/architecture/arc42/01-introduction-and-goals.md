# Introduction and Goals

## Requirements Overview

`regis` judges a container image against a **playbook** of declarative rules
and produces a verdict, a machine-readable report and an HTML report. It lets
a platform decide, in CI and without a human in the loop, whether an image may
enter a catalogue, and lets a person understand that decision afterwards.

### Essential Features

- Analyse an image by digest with pluggable analyzers: vulnerabilities, secrets,
  SBOM, Dockerfile and image linting, freshness, end of life, size, popularity,
  provenance, OpenSSF Scorecard, metadata.
- Evaluate the analysis against a playbook: JSON Logic criteria, rule templates
  instantiated with options, a verdict per rule and for the image.
- Produce a JSON report validated by a versioned schema, plus a Markdown and an
  interactive HTML report that explain each refusal.
- Run as a CLI or a container image (slim and full variants) in any CI.
- Extend: a new analyzer registers through a Python entry point; a new rule is
  written in a playbook, without code.

### Business Context

Teams that run an internal image catalogue need a gate that says, for each
image, whether it is acceptable, and why. Scanners give findings, not
decisions; `regis` turns findings into a verdict against a policy that the
security team writes and audits. Within the OCI workspace, `regis` says
*whether*, `knock` places the image, and `uske` schedules both and records the
outcome. `regis` knows neither of them.

### References

- [`docs/README.md`](../../README.md): user documentation entry point.
- [`docs/reference/`](../../reference/): generated rule and schema reference.

## Scope

In scope: the CLI, the analyzers, playbook evaluation, registry access, report generation, the container images and their supply-chain evidence (signatures, SBOMs, provenance).

Out of scope: running containers (regis is not Docker or Podman), a scanning daemon (regis runs in batches, in CI), hosting a service for several tenants, and the integrations, which live in their own repositories ([section 3](03-context-and-scope.md)).

## Quality Goals

Top quality requirements, in priority order. Every architecture decision must
support them; a lower goal yields to a higher one.

| Priority | Quality Goal | Concrete Scenario |
|:--------:|--------------|-------------------|
| 1 | `#reliable` Reproducibility | The same image digest, evaluated with the same playbook, the same pinned tool versions and the same vulnerability database snapshot (its checksum is recorded in the report, under `results.cve.source`), yields the identical verdict on 10 runs out of 10. |
| 2 | `#usable` Explainability of the verdict | 100 % of failed rules name, in the report, the criterion, the observed value and the expected threshold, so that a refusal is understood without asking the maintainer. |
| 3 | `#operable` CI integrability | The JSON report is validated by a versioned schema (`REPORT_SCHEMA_VERSION`), and no exit code changes meaning outside a major release. |
| 4 | `#flexible` Extensibility | A new analyzer is added through an entry point, without modifying `regis/core/application` or the CLI. |

Detailed quality scenarios are in [section 10](10-quality-requirements.md).

**Quality goal sign-off:** the `regis` maintainer.

## Stakeholders

| Role | Contact | Expectations |
|------|---------|--------------|
| Platform security owner (primary user) | GitHub issues | Can explain, from the report alone, why an image was refused, and defend the gate. |
| Architect consuming the catalogue (secondary user) | GitHub issues | Knows which images are admitted and under which policy. |
| Security team (policy author) | GitHub issues | Auditable playbooks; no silent false negative; a rule change shows in the verdict. |
| CI operators | GitHub issues | Bounded run time, pinned external tools, a light image, stable exit codes. |
| Orchestrators (`uske`, `knock`) | Their repositories | Versioned report schema and stable exit codes they can script against. |
| Open source contributors | Pull requests | Readable architecture, explicit CI gates, an analyzer added without touching the core. |
