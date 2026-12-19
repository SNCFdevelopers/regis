# Spec Delta

## ADDED Requirements

### Requirement: The project analyzers judge the upstream of a mirrored image
regis SHALL take the upstream repository of the analyzed image from `--meta upstream`, else from the latest verified knock lineage attestation on the analyzed digest, verified for the signers configured for the declarations attestation: the `resolvedDependencies` entry named `source` of a `https://slsa.dev/provenance/v1` statement whose build type is `https://knock.dev/buildtypes/transform/v1` (a rebuild), or the `upstream` (`registry`, `name`, `digest`) of a `https://slsa.dev/dependency/v1` statement (a copy). regis SHALL ignore a provenance of another build type. regis SHALL NOT take the upstream from a manifest annotation or a config label. When an upstream is known, `popularity` SHALL query Docker Hub for the upstream repository, or report itself unavailable when the upstream is on another registry; `freshness` SHALL compare the analyzed tag with the upstream `latest`; `versioning` SHALL classify the upstream tags. Their results SHALL carry `upstream` and `upstream_source`, and `upstream_digest` when attested. Without an upstream, these analyzers SHALL behave as before. A failure to read the attestation SHALL be reported in `upstream_gaps` and SHALL NOT fail the analyzer, and so SHALL an attestation of the type that is present but that no configured signer verifies. When `freshness` cannot read the upstream `latest`, it SHALL say why in `upstream_gaps`.

#### Scenario: Attestation signed with another key or identity
- **WHEN** the analyzed digest carries a knock lineage attestation that no configured signer verifies (another key, another keyless identity, or a trusted root that does not cover its certificate, SCT or log entry)
- **THEN** the project analyzers read the analyzed repository and `upstream_gaps` says the attestation is present but not verified

#### Scenario: Docker Hub rate limit
- **WHEN** the upstream is on Docker Hub and its `latest` manifest answers `429`
- **THEN** `freshness` reports `latest_created: null` and `upstream_gaps` names the error

#### Scenario: Image copied by knock
- **WHEN** the analyzed digest carries a verified knock lineage attestation whose source is `docker.io/library/redis`
- **THEN** `versioning` lists the tags of `docker.io/library/redis`, and its result has `upstream: docker.io/library/redis` and `upstream_source: attestation`

#### Scenario: Operator declares the upstream
- **WHEN** the run has `--meta upstream=redis`
- **THEN** the upstream is `docker.io/library/redis` with `upstream_source: meta`, and no attestation is verified

#### Scenario: Upstream outside Docker Hub
- **WHEN** the upstream is `ghcr.io/o/app`
- **THEN** `popularity` does not call Docker Hub and reports `available: false`

#### Scenario: No upstream
- **WHEN** neither `--meta upstream` nor a verified knock lineage attestation exists
- **THEN** the project analyzers read the analyzed repository and their results carry no `upstream` field

### Requirement: The upstream registry never receives the analyzed registry's credentials
regis SHALL read the upstream repository without the `--username` and `--password` given for the analyzed registry. It SHALL use the credentials resolved for the upstream's own host (`--auth`, domain environment variables, Docker config), and none otherwise.

#### Scenario: Mirror with credentials
- **WHEN** regis analyzes a private mirror with `--username` and `--password` and the upstream is on Docker Hub
- **THEN** the upstream tags and manifests are read without those credentials

#### Scenario: Docker Hub credentials
- **WHEN** the run has `--auth docker.io=user:token` and the upstream is on Docker Hub
- **THEN** the upstream is read with `user:token`

### Requirement: The upstream can be read through a pull-through cache
The operator SHALL be able to map an upstream registry to a pull-through cache in `REGIS_UPSTREAM_MIRRORS`, as comma-separated `upstream=host[/prefix]` pairs. When the upstream registry is mapped, regis SHALL read its tags and manifests from `host/prefix/<repository>`, with the credentials resolved for `host`, and SHALL still report the upstream reference itself. A malformed value SHALL stop the run before any analyzer starts.

#### Scenario: Docker Hub through a Harbor proxy cache
- **WHEN** `REGIS_UPSTREAM_MIRRORS=docker.io=harbor.example/dockerhub` and the upstream is `docker.io/library/redis`
- **THEN** the upstream tags are read from `harbor.example/dockerhub/library/redis`, and the result has `upstream: docker.io/library/redis`

#### Scenario: Mistyped cache
- **WHEN** `REGIS_UPSTREAM_MIRRORS=docker.io`
- **THEN** the run stops with an error naming `REGIS_UPSTREAM_MIRRORS`
