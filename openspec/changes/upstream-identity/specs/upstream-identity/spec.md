# Spec Delta

## ADDED Requirements

### Requirement: The project analyzers judge the upstream of a mirrored image
regis SHALL take the upstream repository of the analyzed image from `--meta upstream`, else from the `source` of the latest verified in-toto attestation of predicate type `https://knock.dev/predicate/transform/v1` on the analyzed digest, verified for the signers configured for the declarations attestation. regis SHALL NOT take the upstream from a manifest annotation or a config label. When an upstream is known, `popularity` SHALL query Docker Hub for the upstream repository, or report itself unavailable when the upstream is on another registry; `freshness` SHALL compare the analyzed tag with the upstream `latest`; `versioning` SHALL classify the upstream tags. Their results SHALL carry `upstream` and `upstream_source`, and `upstream_digest` when attested. Without an upstream, these analyzers SHALL behave as before. A failure to read the attestation SHALL be reported in `upstream_gaps` and SHALL NOT fail the analyzer.

#### Scenario: Image copied by knock
- **WHEN** the analyzed digest carries a verified transform attestation with `source: docker.io/library/redis`
- **THEN** `versioning` lists the tags of `docker.io/library/redis`, and its result has `upstream: docker.io/library/redis` and `upstream_source: attestation`

#### Scenario: Operator declares the upstream
- **WHEN** the run has `--meta upstream=redis`
- **THEN** the upstream is `docker.io/library/redis` with `upstream_source: meta`, and no attestation is verified

#### Scenario: Upstream outside Docker Hub
- **WHEN** the upstream is `ghcr.io/o/app`
- **THEN** `popularity` does not call Docker Hub and reports `available: false`

#### Scenario: No upstream
- **WHEN** neither `--meta upstream` nor a verified transform attestation exists
- **THEN** the project analyzers read the analyzed repository and their results carry no `upstream` field

### Requirement: The upstream registry never receives the analyzed registry's credentials
regis SHALL read the upstream repository without the `--username` and `--password` given for the analyzed registry.

#### Scenario: Mirror with credentials
- **WHEN** regis analyzes a private mirror with `--username` and `--password` and the upstream is on Docker Hub
- **THEN** the upstream tags and manifests are read without those credentials
