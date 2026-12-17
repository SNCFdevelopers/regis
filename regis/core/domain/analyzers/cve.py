"""CVE analyzer — scans images for vulnerabilities using grype."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.context import AnalysisContext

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
                "condition": {
                    "<=": [
                        {"var": "results.cve.fixed_count"},
                        {"var": "criterion.params.max_count"},
                    ]
                },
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
                "condition": {
                    "<=": [
                        {
                            "get": [
                                {"var": "results.cve"},
                                {"cat": [{"var": "criterion.params.level"}, "_count"]},
                            ]
                        },
                        {"var": "criterion.params.max_count"},
                    ]
                },
                "messages": {
                    "pass": "Number of ${criterion.params.level} vulnerabilities is within limits.",  # nosec B105
                    "fail": "Image has ${results.cve.${criterion.params.level}_count} ${criterion.params.level} CVEs (max allowed: ${criterion.params.max_count}).",
                },
            },
            {
                "slug": "cve-count-by-package",
                "description": (
                    "Max allowed vulnerabilities of a severity in some package types "
                    "(grype artifact types: deb, apk, rpm, go-module, binary, "
                    "java-archive, python, npm, …), optionally only those with or "
                    "without a fix."
                ),
                "level": "warning",
                "tags": ["security"],
                "params": {
                    "level": "critical",
                    "max_count": 0,
                    "package_types": [],
                    "exclude_package_types": False,
                    "fix": "any",
                    "fix_states": [],
                    "known_exploited": "any",
                    "min_epss": 0,
                },
                "condition": {
                    "<=": [
                        {
                            "cve_count": [
                                {"var": "results.cve.targets"},
                                {"var": "criterion.params"},
                            ]
                        },
                        {"var": "criterion.params.max_count"},
                    ]
                },
                "messages": {
                    "pass": "${criterion.params.level} vulnerabilities in package types ${criterion.params.package_types} (excluded: ${criterion.params.exclude_package_types}, fix: ${criterion.params.fix}) are within limits.",  # nosec B105
                    "fail": "Image has more than ${criterion.params.max_count} ${criterion.params.level} vulnerabilities in package types ${criterion.params.package_types} (excluded: ${criterion.params.exclude_package_types}, fix: ${criterion.params.fix}).",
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
                "params": {
                    "level": "any",
                    "max_count": 0,
                    # Every package type: excluding none of them.
                    "package_types": [],
                    "exclude_package_types": True,
                    "fix": "any",
                    "fix_states": [],
                    "known_exploited": "yes",
                    "min_epss": 0,
                },
                "condition": {
                    "<=": [
                        {
                            "cve_count": [
                                {"var": "results.cve.targets"},
                                {"var": "criterion.params"},
                            ]
                        },
                        {"var": "criterion.params.max_count"},
                    ]
                },
                "messages": {
                    "pass": "No more than ${criterion.params.max_count} known exploited vulnerabilities.",  # nosec B105
                    "fail": "Image has more than ${criterion.params.max_count} vulnerabilities listed in CISA KEV.",
                },
            },
        ]

    @classmethod
    def database_of(cls, report: dict[str, Any]) -> dict[str, Any] | None:
        """Return the build date, version and checksum of the vulnerability database."""
        source = report.get("source") or {}
        database = {
            key: source[key]
            for key in ("built_at", "version", "checksum")
            if source.get(key)
        }
        return database or None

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

    def analyze(self, ctx: AnalysisContext) -> dict[str, Any]:
        """Run grype analysis and return a report dict."""
        data = ctx.tools.scan_vulnerabilities(ctx.image)
        repository = ctx.image.repository
        tag = ctx.image.tag

        counts = {field: 0 for field in _SEVERITY_FIELD.values()}
        fixed_count = 0
        grouped: dict[str, list[dict[str, Any]]] = {}

        for match in data.get("matches", []):
            vuln = match.get("vulnerability", {})
            artifact = match.get("artifact", {})
            severity = vuln.get("severity", "Unknown")
            counts[_SEVERITY_FIELD.get(severity, "unknown_count")] += 1

            fix = vuln.get("fix", {})
            if fix.get("state") == "fixed":
                fixed_count += 1
            fixed_versions = fix.get("versions") or []

            entry: dict[str, Any] = {
                "VulnerabilityID": vuln.get("id", ""),
                "PkgName": artifact.get("name", ""),
                "InstalledVersion": artifact.get("version", ""),
                "FixedVersion": fixed_versions[0] if fixed_versions else "",
                "Severity": severity.upper(),
                "Fixed": fix.get("state") == "fixed",
                "FixState": fix.get("state") or "unknown",
                "Title": vuln.get("id", ""),
                "Description": vuln.get("description", ""),
            }
            entry.update(self._exploitation(vuln))
            atype = artifact.get("type", "unknown")
            grouped.setdefault(atype, []).append(entry)

        targets = [
            {"Target": atype, "Vulnerabilities": vulns}
            for atype, vulns in sorted(grouped.items())
        ]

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
            "targets": targets,
            "source": self._source_from_descriptor(data.get("descriptor", {})),
        }
