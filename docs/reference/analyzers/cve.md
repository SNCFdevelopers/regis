# cve

The `cve` analyzer scans container images for vulnerabilities (CVEs) using the [grype](https://github.com/anchore/grype) CLI.

## Overview

- **Analyzer Name**: `cve`
- **Tool Dependency**: `grype`
- **Output Schema**: [`cve.schema.json`](../../../regis/schemas/analyzer/cve.schema.json)

## Functionality

This analyzer detects CVEs in OS packages and language-specific dependencies, grouping
findings by severity (`critical`, `high`, `medium`, `low`, `negligible`, `unknown`) and
tracking whether each vulnerability has an available fix.

## Triage signals

Each vulnerability keeps grype's fix state (`FixState`: `fixed`, `not-fixed`, `wont-fix`,
`unknown`), its CISA KEV listing (`KnownExploited`, `KEVDateAdded`), its EPSS score and percentile,
and grype's `Risk`. The HTML and Markdown reports open with a **Vulnerability triage** view: matches
per fix state, the vulnerabilities listed in KEV, the five highest EPSS scores, and the advisories
without a CVE identifier.

An advisory known only by a GHSA identifier can never be listed in KEV, so a rule on
`KnownExploited` never counts it. `without_cve_id_count` gives how many distinct advisories are in
that case, for a rule or a reviewer to see them.

## Default Rules

The following rule templates are provided by default:

| Slug            | Title                                                  | Level     |
| :-------------- | :----------------------------------------------------- | :-------- |
| `cve-count`     | Max allowed violations for a given severity level.     | `warning` |
| `fix-available` | All vulnerabilities should be fixed if a patch exists. | `warning` |

`cve-count` is a template — instantiate it once per severity level you want to enforce
(via `options.level` and `options.max_count`).
