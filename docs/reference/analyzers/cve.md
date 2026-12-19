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

## Filtering vulnerabilities in CEL

`results.cve.vulnerabilities` is one flat list: an entry per match, a vulnerability on one
package, with its package type in `PkgType` (`deb`, `apk`, `go-module`, `python`…, or
`unknown`). A rule filters it with CEL, the language admission rules already use at the cluster.
The `cve-matching` criterion takes the filter as its `where` option, a predicate on one
vulnerability `v`, and fails when more than `max_count` vulnerabilities match:

```yaml
rules:
  # A critical vulnerability in an OS package that an upgrade fixes.
  - provider: cve
    criterion: cve-matching
    slug: cve-critical-os-fixable
    level: critical
    options:
      where: 'v.Severity == "CRITICAL" && v.PkgType in ["deb", "apk"] && v.Fixed'
  # Likely to be exploited and nobody plans a fix.
  - provider: cve
    criterion: cve-matching
    slug: cve-exploitable-unfixed
    level: critical
    options:
      where: 'v.FixState == "not-fixed" && has(v.EPSS) && v.EPSS >= 0.1'
```

- `EPSS`, `EPSSPercentile`, `Risk` and `KEVDateAdded` are absent when grype has no value (an
  advisory without a CVE identifier has no EPSS score). Test them with `has(v.EPSS)` first: a
  filter that reads a missing field makes the rule `incomplete`.
- `Severity` is upper case (`CRITICAL`, `HIGH`…), as the report shows it.
- The playbook refuses to load when `where` is not CEL, or reads a field a vulnerability does not
  have (`v.FixStat`).
- The rule's report keeps `results.cve.vulnerabilities` as `<list of N>` in `observed`, not every
  field it read.

`cve-known-exploited` is the same count with the filter `v.KnownExploited`.

## Default Rules

The following rule templates are provided by default:

| Slug            | Title                                                  | Level     |
| :-------------- | :----------------------------------------------------- | :-------- |
| `cve-count`     | Max allowed violations for a given severity level.     | `warning` |
| `fix-available` | All vulnerabilities should be fixed if a patch exists. | `warning` |

`cve-count` is a template — instantiate it once per severity level you want to enforce
(via `options.level` and `options.max_count`).
