"""CVE analyzer — scans images for vulnerabilities using grype."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.context import AnalysisContext
from regis.core.domain.cve_signals import without_cve_id
from regis.core.domain.vex import (
    SUPPRESSING,
    Image,
    attested_documents,
    decide,
    parse_purl,
    statements_of,
)

logger = logging.getLogger(__name__)

#: Maps grype severity strings to the report's count field.
_SEVERITY_FIELD = {
    "Critical": "critical_count",
    "High": "high_count",
    "Medium": "medium_count",
    "Low": "low_count",
    "Negligible": "negligible_count",
    "Unknown": "unknown_count",
}


class CveAnalyzer(BaseAnalyzer):
    """Scan an image for vulnerabilities using grype."""

    name = "cve"
    schema_file = "analyzer/cve.schema.json"
    tool = "grype"
    depends_on = "database"

    @classmethod
    def default_criteria(cls) -> list[dict[str, Any]]:
        return [
            {
                "slug": "fix-available",
                "description": "All vulnerabilities should be fixed if a patch exists.",
                "level": "warning",
                "tags": ["security"],
                "params": {"max_count": 0},
                "condition": "results.cve.fixed_count <= criterion.params.max_count",
                "messages": {
                    "pass": "All vulnerabilities with available fixes have been patched.",  # nosec B105
                    "fail": "Image has ${results.cve.fixed_count} vulnerabilities with available fixes.",
                },
            },
            {
                "slug": "cve-count",
                "description": "Max allowed violations for a given severity level.",
                "level": "warning",
                "tags": ["security"],
                "params": {"level": "critical", "max_count": 0},
                "condition": 'results.cve[criterion.params.level + "_count"] <= criterion.params.max_count',
                "messages": {
                    "pass": "Number of ${criterion.params.level} vulnerabilities is within limits.",  # nosec B105
                    "fail": "Image has ${results.cve.${criterion.params.level}_count} ${criterion.params.level} CVEs (max allowed: ${criterion.params.max_count}).",
                },
            },
            {
                "slug": "cve-matching",
                "description": (
                    "Max allowed vulnerabilities that match a CEL predicate on one "
                    "vulnerability, `v`: its severity, package type, fix state, "
                    "CISA KEV listing, EPSS score… For example "
                    '`v.FixState == "not-fixed" && has(v.EPSS) && v.EPSS >= 0.1`.'
                ),
                "level": "warning",
                "tags": ["security"],
                "params": {"max_count": 0},
                # `where` is a CEL expression, put into the condition (cel.splice).
                "expression_params": ["where"],
                "condition": (
                    "results.cve.vulnerabilities.filter(v, ${criterion.params.where})"
                    ".size() <= criterion.params.max_count"
                ),
                "messages": {
                    "pass": "No more than ${criterion.params.max_count} vulnerabilities match ${criterion.params.where}.",  # nosec B105
                    "fail": "Image has more than ${criterion.params.max_count} vulnerabilities that match ${criterion.params.where}.",
                },
            },
            {
                "slug": "vex-suppressed",
                "description": (
                    "Max allowed findings set aside by an OpenVEX statement that match "
                    "a CEL predicate on one of them, `v`. For example, refuse a "
                    'statement given as a file: `v.VexSource != "attestation"`, or '
                    "one older than six months: "
                    "`days_until(v.VexTimestamp) < -180`."
                ),
                "level": "warning",
                "tags": ["security"],
                "params": {"max_count": 0},
                "expression_params": ["where"],
                "condition": (
                    "results.cve.suppressed.filter(v, ${criterion.params.where})"
                    ".size() <= criterion.params.max_count"
                ),
                "messages": {
                    "pass": "No more than ${criterion.params.max_count} findings set aside by VEX match ${criterion.params.where}.",  # nosec B105
                    "fail": "More than ${criterion.params.max_count} findings set aside by VEX match ${criterion.params.where}.",
                },
            },
            {
                "slug": "cve-known-exploited",
                "description": (
                    "Max allowed vulnerabilities listed in the CISA Known Exploited "
                    "Vulnerabilities catalog, whatever their severity."
                ),
                "level": "warning",
                "tags": ["security"],
                "params": {"max_count": 0},
                "condition": (
                    "results.cve.vulnerabilities.filter(v, v.KnownExploited)"
                    ".size() <= criterion.params.max_count"
                ),
                "messages": {
                    "pass": "No more than ${criterion.params.max_count} known exploited vulnerabilities.",  # nosec B105
                    "fail": "Image has more than ${criterion.params.max_count} vulnerabilities listed in CISA KEV.",
                },
            },
        ]

    @classmethod
    def database_of(cls, report: dict[str, Any]) -> dict[str, Any] | None:
        """Return the ``source`` block: it describes the vulnerability database."""
        source = report.get("source")
        return source if isinstance(source, dict) else None

    @staticmethod
    def _source_from_descriptor(descriptor: dict[str, Any]) -> dict[str, Any]:
        """Build the source freshness block from grype's descriptor.db.status."""
        status = (descriptor.get("db") or {}).get("status") or {}
        source: dict[str, Any] = {
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
        if status.get("built"):
            source["built_at"] = status["built"]
        if status.get("schemaVersion"):
            source["version"] = status["schemaVersion"]
        frm = status.get("from") or ""
        if frm:
            checksum = parse_qs(urlparse(frm).query).get("checksum", [None])[0]
            if checksum:
                source["checksum"] = unquote(checksum)
        return source

    @staticmethod
    def _exploitation(vuln: dict[str, Any]) -> dict[str, Any]:
        """Keep grype's exploitation signals: CISA KEV, EPSS and its risk score."""
        kev = [k for k in vuln.get("knownExploited") or [] if isinstance(k, dict)]
        out: dict[str, Any] = {"KnownExploited": bool(kev)}
        added = sorted(k["dateAdded"] for k in kev if k.get("dateAdded"))
        if added:
            out["KEVDateAdded"] = added[0]
        epss = [e for e in vuln.get("epss") or [] if isinstance(e, dict)]
        if epss and isinstance(epss[0].get("epss"), (int, float)):
            out["EPSS"] = epss[0]["epss"]
            if isinstance(epss[0].get("percentile"), (int, float)):
                out["EPSSPercentile"] = epss[0]["percentile"]
        if isinstance(vuln.get("risk"), (int, float)):
            out["Risk"] = vuln["risk"]
        return out

    @classmethod
    def inputs_of(
        cls, report: dict[str, Any], declared: Mapping[str, Any]
    ) -> Mapping[str, Any] | None:
        """The OpenVEX documents the result applied, when there were any."""
        documents = (report.get("vex") or {}).get("documents")
        return {"vex": documents} if documents else None

    def analyze(self, ctx: AnalysisContext) -> dict[str, Any]:
        """Run grype analysis and return a report dict."""
        data = ctx.tools.scan_vulnerabilities(ctx.image)
        attested = attested_documents(ctx.image, ctx.inspector, ctx.tools)
        documents = [*ctx.vex_documents, *attested.documents]
        statements = [s for d in documents for s in statements_of(d)]
        image = Image(ctx.image.registry, ctx.image.repository, attested.digest)
        suppressed: list[dict[str, Any]] = []
        repository = ctx.image.repository
        tag = ctx.image.tag

        counts = {field: 0 for field in _SEVERITY_FIELD.values()}
        fixed_count = 0
        vulnerabilities: list[dict[str, Any]] = []
        advisory_ids: set[str] = set()

        for match in data.get("matches", []):
            vuln = match.get("vulnerability", {})
            artifact = match.get("artifact", {})
            severity = vuln.get("severity", "Unknown")
            fix = vuln.get("fix", {})
            fixed_versions = fix.get("versions") or []

            entry: dict[str, Any] = {
                "VulnerabilityID": vuln.get("id", ""),
                "PkgName": artifact.get("name", ""),
                "PkgType": artifact.get("type") or "unknown",
                "InstalledVersion": artifact.get("version", ""),
                "FixedVersion": fixed_versions[0] if fixed_versions else "",
                "Severity": severity.upper(),
                "Fixed": fix.get("state") == "fixed",
                "FixState": fix.get("state") or "unknown",
                "Title": vuln.get("id", ""),
                "Description": vuln.get("description", ""),
            }
            entry.update(self._exploitation(vuln))
            purl = artifact.get("purl")
            if purl:
                entry["Purl"] = purl
            if statements:
                related = [
                    r.get("id", "")
                    for r in match.get("relatedVulnerabilities") or []
                    if isinstance(r, dict)
                ]
                statement = decide(
                    statements,
                    image,
                    [entry["VulnerabilityID"], *related],
                    parse_purl(purl),
                )
                if statement:
                    entry.update(statement.fields())
                    if statement.status in SUPPRESSING:
                        # Set aside, not dropped: the report says on whose word.
                        suppressed.append(entry)
                        continue
            counts[_SEVERITY_FIELD.get(severity, "unknown_count")] += 1
            if entry["Fixed"]:
                fixed_count += 1
            advisory_ids.add(entry["VulnerabilityID"])
            vulnerabilities.append(entry)

        return {
            "analyzer": self.name,
            "repository": repository,
            "tag": tag,
            "scanner_version": str(
                data.get("descriptor", {}).get("version", "unknown")
            ),
            "vulnerability_count": sum(counts.values()),
            **counts,
            "fixed_count": fixed_count,
            # A GHSA-only advisory cannot match CISA KEV: a KEV-based rule passes
            # it silently, so the report says how many there are (#906).
            "without_cve_id_count": len(
                {vid for vid in advisory_ids if vid and without_cve_id(vid)}
            ),
            # One flat list, so a CEL rule filters it in one pass (#906).
            "vulnerabilities": sorted(vulnerabilities, key=lambda v: v["PkgType"]),
            "suppressed": sorted(suppressed, key=lambda v: v["PkgType"]),
            "suppressed_count": len(suppressed),
            **self._vex_block(documents, attested.gaps),
            "source": self._source_from_descriptor(data.get("descriptor", {})),
        }

    @staticmethod
    def _vex_block(documents: list[Any], gaps: tuple[str, ...]) -> dict[str, Any]:
        """The OpenVEX documents applied and why some could not be: absent when none."""
        if not documents and not gaps:
            return {}
        return {
            "vex": {
                "documents": [d.describe() for d in documents],
                "gaps": list(gaps),
            }
        }
