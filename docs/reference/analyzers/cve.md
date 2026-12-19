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

## OpenVEX statements

A team that knows a vulnerability does not affect its image says so in an
[OpenVEX](https://github.com/openvex/spec) document. regis takes two sources, both the operator's
word (ADR local/0023):

| `VexSource` | Where from |
| :--- | :--- |
| `file` | `regis analyze --vex FILE` (repeatable, `REGIS_VEX`). A file that is not OpenVEX stops the run. |
| `attestation` | An attestation of predicate type `https://openvex.dev/ns` (`cosign attest --type openvex`) on the analyzed digest, verified for the declarations signers (`REGIS_DECLARATIONS_*`). One that no trusted signer verified is not used: `vex.gaps` says why. |

A statement applies to a finding when it names the finding's identifier (or one of grype's related
identifiers, the CVE of a GHSA advisory) and a product that is this image: `pkg:oci/<name>`, with
`repository_url` and a digest version checked when given. Its subcomponents, compared with each
finding's `Purl`, narrow it to some packages. A package as the product covers every image that ships
it. When several statements apply, the latest wins.

- `not_affected` and `fixed` set the finding aside: it moves to `results.cve.suppressed`, with
  `VexStatus`, `VexJustification`, `VexSource`, `VexDocument`, `VexAuthor` and `VexTimestamp`. The
  counts and `vulnerabilities` leave it out. The reports list it under **Set aside by OpenVEX**.
- `affected` and `under_investigation` keep the finding and annotate it.
- `vex.documents` lists each document applied with its digest, so a cached result tells apart a
  run with other statements.

The `vex-suppressed` criterion judges what was set aside, with a CEL predicate `where`:

```yaml
rules:
  # Only a signed attestation may set a finding aside.
  - provider: cve
    criterion: vex-suppressed
    slug: vex-attested-only
    options: { where: 'v.VexSource != "attestation"' }
  # A statement older than six months must be renewed.
  - provider: cve
    criterion: vex-suppressed
    slug: vex-recent
    options: { where: 'days_until(v.VexTimestamp) < -180' }
```

## Default Rules

The following rule templates are provided by default:

| Slug            | Title                                                  | Level     |
| :-------------- | :----------------------------------------------------- | :-------- |
| `cve-count`     | Max allowed violations for a given severity level.     | `warning` |
| `fix-available` | All vulnerabilities should be fixed if a patch exists. | `warning` |

`cve-count` is a template — instantiate it once per severity level you want to enforce
(via `options.level` and `options.max_count`).
