# endoflife

The `endoflife` analyzer checks the support status of the software in the image using the [endoflife.date](https://endoflife.date) API.

## Overview

- **Analyzer Name**: `endoflife`
- **External API**: `https://endoflife.date/api`
- **Output Schema**: [`endoflife.schema.json`](../../../regis/schemas/analyzer/endoflife.schema.json)

## Functionality

This analyzer identifies the "product" (e.g., `python`, `node`, `nginx`) from the image repository name and fetches its lifecycle data. It then matches the image tag against available release cycles to determine:

- Whether the version is officially supported.
- The End-of-Life (EOL) date.
- The latest available version in that release cycle.

## Mappings

RegiS includes a built-in mapping for many popular official images to their corresponding `endoflife.date` product slugs. For example:

- `python` -> `python`
- `postgres` -> `postgresql`
- `node` -> `nodejs`
- `golang` -> `go`

## Declaring the product and version

When the image name or the tag does not give them (`myorg/api:2.4.1`), declare them:

- the operator, with `--meta analyzers.endoflife.product=nodejs` and `--meta analyzers.endoflife.version=22`;
- the operator again, with a signed declarations attestation on the digest (see [Analyzer inputs](../../concepts/playbooks.md#analyzer-inputs));
- the producer, with the manifest annotations or config labels `io.regis.endoflife.product` and `io.regis.endoflife.version`.

`--meta` wins, then the attestation, the annotation, the label, the guess. For a mirrored image whose
upstream is known ([Mirrored images](../../concepts/playbooks.md#mirrored-images)), the product is
guessed from the upstream repository name instead of the mirror's (`product_source: upstream`). A value that fails the
field's schema is never used, `--meta` included, and is listed in `rejected_inputs`. The report says
which source was used: `product_source` and `version_source` are `meta`, `attestation`,
`annotation`, `label`, `upstream` (product only) or `guess`. See
[Analyzer inputs](../../concepts/playbooks.md#analyzer-inputs) and the
[`product-not-self-declared`](../rules/endoflife/product-not-self-declared.md) and
[`version-not-self-declared`](../rules/endoflife/version-not-self-declared.md) criteria.
