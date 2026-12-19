# Proposal

Issue served: SNCFdevelopers/regis#991

## Why

Most images judged in a registry pipeline are copies: an importer pulls them from Docker Hub and pushes them to an internal registry. `popularity`, `freshness` and `versioning` judge the upstream project but read the mirror. For a mirrored image, `popularity` is always empty, `freshness` compares the tag with whatever was imported as `latest`, and `versioning` classifies the tags the importer chose.

## What Changes

- regis learns the upstream repository of the analyzed image from, in this order, `--meta upstream` and the source in knock's lineage attestation on the analyzed digest: a SLSA provenance of build type `https://knock.dev/buildtypes/transform/v1` for a rebuild, SLSA `https://slsa.dev/dependency/v1` for a copy (knock ADR 0069, knock#390). The attestation is verified for the signers of the declarations attestation (ADR local/0023, `REGIS_DECLARATIONS_*`). knock computes `source` when it copies or rebuilds an image; regis never guesses the upstream and never reads it from a label or an annotation.
- The upstream is resolved once per run, on first use: a run without a project analyzer verifies nothing more.
- `popularity` asks Docker Hub about the upstream repository, and reports nothing for an upstream on another registry. `freshness` compares the analyzed tag with the upstream `latest`. `versioning` lists the upstream tags.
- Their results carry `upstream`, `upstream_source` (`meta` or `attestation`), `upstream_digest` and `upstream_gaps`. These fields are optional, so older reports stay valid.
- The upstream registry is read anonymously: the credentials of the analyzed registry are never sent to it.

Out of scope, still open on the issue: Docker Hub rate limits for `freshness` across a fleet, and whether `endoflife` takes `upstream` as its first guess for the product.

## Capabilities

### New Capabilities

- `upstream-identity`: the project analyzers judge the upstream of a mirrored image.

### Modified Capabilities

## Impact

```
regis/core/domain/upstream.py                 parse, resolve and share the upstream
regis/core/domain/context.py                  ctx.upstream(), ctx.upstream_inspector()
regis/core/application/analyze_image.py       one lookup per run, upstream inspector factory
regis/adapters/driving/cli/composition.py     anonymous upstream inspector
regis/core/domain/analyzers/                  popularity, freshness, versioning
regis/schemas/                                upstream fields, --meta upstream
docs/concepts/playbooks.md, docs/reference    Mirrored images, regenerated reference
```

No new dependency, no new tool call when the run has no project analyzer.
