"""Render playbook verdicts as SARIF 2.1.0 for GitHub Code Scanning et al.

Maps playbook *rule outcomes* (verdicts), not raw analyzer findings: each
evaluated rule becomes a reportingDescriptor, each breach a result. Regis'
three severity levels map to SARIF ``level`` plus a numeric ``security-severity``
(0-10) that GitHub reads to bucket Critical/High/Low.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

DOCS_BASE = "https://github.com/SNCFdevelopers/regis/blob/main/docs/reference/rules"

# Regis level -> (SARIF level, security-severity). security-severity buckets in
# GitHub: >=9.0 Critical, 7.0-8.9 High, 4.0-6.9 Medium, <4.0 Low.
_LEVEL_MAP: dict[str, tuple[str, str]] = {
    "critical": ("error", "9.0"),
    "warning": ("warning", "7.0"),
    "info": ("note", "2.0"),
}
_DEFAULT_LEVEL = ("note", "2.0")


def _sarif_level(regis_level: Any) -> tuple[str, str]:
    return _LEVEL_MAP.get(str(regis_level).lower(), _DEFAULT_LEVEL)


def _help_uri(rule: dict[str, Any]) -> str | None:
    criterion = rule.get("criterion")
    if not criterion:
        return None
    analyzers = rule.get("analyzers") or []
    category = analyzers[0] if analyzers else "core"
    return f"{DOCS_BASE}/{category}/{criterion}.md"


def _fingerprint(slug: str, req: dict[str, Any]) -> str:
    # Stable across rebuilds: keyed on (rule, repo:tag), never the digest.
    key = f"{slug}|{req.get('registry')}/{req.get('repository')}:{req.get('tag')}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def _run_names(playbooks: list[dict[str, Any]]) -> list[str]:
    """Name each playbook's run, telling apart the playbooks that share a name."""
    names: list[str] = []
    for playbook in playbooks:
        base = name = str(playbook.get("playbook_name") or "playbook").replace("/", "-")
        nth = 1
        while name in names:
            nth += 1
            name = f"{base}-{nth}"
        names.append(name)
    return names


def build_sarif(
    report: dict[str, Any],
    *,
    report_url: str = "",
    dockerfile: str | None = "Dockerfile",
) -> dict[str, Any]:
    """Build the SARIF document (dict) from a judged report: one run per playbook.

    A report no playbook judged gives one empty run: regis ran, nothing was judged.
    """
    playbooks = report.get("playbooks") or []
    category = f"regis/{(report.get('request') or {}).get('repository')}"
    runs = [
        # GitHub Code Scanning refuses two runs of one category in a file. It reads
        # the category up to the last "/", hence the one that ends the id.
        _build_run(
            report,
            playbook,
            run_id=f"{category}/{name}/",
            report_url=report_url,
            dockerfile=dockerfile,
        )
        for playbook, name in zip(playbooks, _run_names(playbooks), strict=True)
    ] or [
        _build_run(
            report,
            {},
            run_id=f"{category}/",
            report_url=report_url,
            dockerfile=dockerfile,
        )
    ]
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": runs,
    }


def _build_run(
    report: dict[str, Any],
    playbook: dict[str, Any],
    *,
    run_id: str,
    report_url: str,
    dockerfile: str | None,
) -> dict[str, Any]:
    """Build the SARIF run of one playbook's verdict."""
    req = report.get("request", {})
    rules = playbook.get("rules") or []

    descriptors: list[dict[str, Any]] = []
    index: dict[str, int] = {}
    for r in rules:
        slug = r.get("slug", "")
        index[slug] = len(descriptors)
        level, sev = _sarif_level(r.get("level", "info"))
        descriptor: dict[str, Any] = {
            "id": slug,
            "name": "".join(p.capitalize() for p in slug.split("-")),
            "shortDescription": {"text": r.get("description") or slug},
            "defaultConfiguration": {"level": level},
            "properties": {
                "tags": r.get("tags", []),
                "security-severity": sev,
                "regis-level": r.get("level"),
            },
        }
        uri = _help_uri(r)
        if uri:
            descriptor["helpUri"] = uri
        descriptors.append(descriptor)

    results: list[dict[str, Any]] = []
    for r in rules:
        if r.get("status") != "failed":  # breaches only (skip pass + incomplete)
            continue
        slug = r.get("slug", "")
        level, sev = _sarif_level(r.get("level", "info"))
        text = r.get("message") or slug
        markdown = text + (
            f"  \n[Full Regis report]({report_url})" if report_url else ""
        )
        result: dict[str, Any] = {
            "ruleId": slug,
            "ruleIndex": index[slug],
            # kind="fail" marks this as a governance verdict, not a vulnerability:
            # houba keys on result.kind to bucket it under policy.* instead of
            # vuln.*. A clean run instead emits a single kind="pass" receipt
            # below, so "evaluated & clean" is distinguishable from "never ran".
            "kind": "fail",
            "level": level,
            "message": {"text": text, "markdown": markdown},
            "partialFingerprints": {"regisRuleRepo/v1": _fingerprint(slug, req)},
            "properties": {
                "security-severity": sev,
                "regis-level": r.get("level"),
                "image": req.get("url"),
            },
        }
        # GitHub Code Scanning rejects results without a location, so every
        # result is anchored at the Dockerfile (the artifact the image was built
        # from) by default. Pass dockerfile=None only for a consumer that
        # tolerates location-less results.
        if dockerfile:
            result["locations"] = [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": dockerfile},
                        "region": {"startLine": 1},
                    }
                }
            ]
        results.append(result)

    # Positive coverage receipt. A clean run (rules evaluated, zero breaches)
    # would otherwise be an empty SARIF run -- indistinguishable from "Regis
    # never ran" once every breach counter reads zero. Emit one kind="pass"
    # result, keyed to the digest, so a present run proves governance happened
    # for this exact image. houba buckets on result.kind, so it surfaces as a
    # policy pass with no consumer change. Skipped entirely when no rules were
    # evaluated (truly not governed) or when breaches already prove the run.
    if rules and not results:
        receipt_index = len(descriptors)
        descriptors.append(
            {
                "id": "regis-evaluated",
                "name": "RegisEvaluated",
                "shortDescription": {
                    "text": "Image evaluated by Regis; no policy rule was breached."
                },
                "defaultConfiguration": {"level": "none"},
            }
        )
        receipt_properties: dict[str, Any] = {
            "image": req.get("url"),
            "digest": req.get("digest"),
            "evaluated": len(rules),
        }
        receipt: dict[str, Any] = {
            "ruleId": "regis-evaluated",
            "ruleIndex": receipt_index,
            "kind": "pass",
            "level": "none",
            "message": {
                "text": "Regis evaluated this image; no policy rule was breached."
            },
            "properties": receipt_properties,
        }
        if dockerfile:
            receipt["locations"] = [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": dockerfile},
                        "region": {"startLine": 1},
                    }
                }
            ]
        results.append(receipt)

    run: dict[str, Any] = {
        "tool": {
            "driver": {
                "name": "Regis",
                "informationUri": "https://github.com/SNCFdevelopers/regis",
                "version": str(report.get("version", "")),
                "rules": descriptors,
            }
        },
        "automationDetails": {"id": run_id},
        "results": results,
    }
    # Tamper-evident pin of the resolved ruleset: lets a consumer reject a verdict
    # reached under a loosened or swapped playbook, breached or clean.
    if playbook.get("ruleset_hash"):
        run["properties"] = {"ruleset_hash": playbook["ruleset_hash"]}
    return run


def render_sarif(
    report: dict[str, Any],
    *,
    report_url: str = "",
    dockerfile: str | None = "Dockerfile",
) -> str:
    """Render the report as a SARIF 2.1.0 JSON string."""
    return json.dumps(
        build_sarif(report, report_url=report_url, dockerfile=dockerfile),
        indent=2,
        ensure_ascii=False,
    )
