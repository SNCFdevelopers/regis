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
- the operator again, with the manifest annotations `io.regis.endoflife.product` and `io.regis.endoflife.version`, stamped when the image is copied in;
- the producer, with the config labels of the same names.

`--meta` wins, then the annotation, the label, the guess. The report says which one was used:
`product_source` and `version_source` are `meta`, `annotation`, `label` or `guess`. See
[Analyzer inputs](../../concepts/playbooks.md#analyzer-inputs) and the
[`product-not-self-declared`](../rules/endoflife/product-not-self-declared.md) criterion.
