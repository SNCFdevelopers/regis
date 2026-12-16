# Proposal

## Why

Some admission criteria are already recorded outside the image: a security approval per product and major version, a support contract, a signed-off exception. They sit behind an authenticated HTTP API, such as Microsoft Graph list items or an internal registry's REST endpoint. Regis cannot read them, so the criterion lives outside the tool, and a refusal never says whether the record is missing, holds the wrong value or has expired (#911).

## What Changes

- A new core analyzer, `document`, fetches one JSON document per configured **source** and extracts named **facts** from it. Sources are declared in a YAML file given with `--source FILE` (`REGIS_SOURCES`), never in the playbook. A source names a URL template, how to authenticate (a header filled from an environment variable), where the candidates are, how to pick one, and which path holds each fact.
- The URL template takes its variables from `--meta` (for example `${metadata.product}` and `${metadata.major}`), URL-encoded, so the caller chooses what is looked up. The analyzer knows nothing about images, versions or approvals.
- Output, per source: `status` (`found`, `missing` or `ambiguous`), the extracted `facts`, and what was read (URL, `ETag` or `Last-Modified` when the server sends one, fetch time), so a verdict can be reproduced.
- Three rule templates assert on facts, each with its own failure message: `document-found`, `fact-in-set` and `fact-not-before` (a date fact later than today plus a margin, in days).
- Each source has a `timeout` (30 seconds by default). An unreachable source, a refused token or a document that is not JSON makes the analyzer fail. Every rule that reads it is then `incomplete`, never `passed`, as #903 requires.

Out of scope: who may give an approval, writing to the source, caching between runs, and a repository-level allowlist of image sources (its own issue).

## Capabilities

### New Capabilities

- `http-document`: how regis reads facts from an external JSON document and how a playbook asserts on them.

### Modified Capabilities

## Impact

- New `regis/core/domain/analyzers/document.py`, its schema `regis/schemas/analyzer/document.schema.json`, an entry point in `pyproject.toml`.
- A `DocumentFetcher` port in `regis/core/ports/`, implemented with `requests` (already a runtime dependency) in `regis/adapters/driven/`. No new dependency.
- `regis analyze` gains `--source` (repeatable, `REGIS_SOURCES`). The analyzer runs outside the generic `cls()` loop, as `metadata` does, because it needs its configuration.
- A JSON Logic operation `days_until` for `fact-not-before`.
- `docs/reference` regenerated; a how-to page on declaring a source.
