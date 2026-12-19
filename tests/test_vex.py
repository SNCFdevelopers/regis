"""OpenVEX statements set cve findings aside, on the operator's word (#1000)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from regis.core.domain.analyzers.cve import CveAnalyzer
from regis.core.domain.context import AnalysisContext
from regis.core.domain.errors import RegistryError, ToolError
from regis.core.domain.rules.evaluator import evaluate_rules
from regis.core.domain.vex import (
    PREDICATE_TYPE,
    Image,
    VexDocument,
    VexError,
    attested_documents,
    check_document,
    decide,
    parse_purl,
    statements_of,
)
from regis.core.model.image_reference import ImageReference
from tests.fakes import FakeImageInspector, FakeToolRunner

DIGEST = "sha256:" + "a" * 64
IMAGE = ImageReference(registry="docker.io", repository="library/redis", tag="7")
OCI = "pkg:oci/redis?repository_url=index.docker.io/library/redis"
LIBC = "pkg:deb/debian/libc6@2.36-9?arch=amd64&distro=debian-12"


def _doc(*statements: dict[str, Any], **extra: Any) -> dict[str, Any]:
    return {
        "@context": "https://openvex.dev/ns/v0.2.0",
        "@id": "https://example.org/vex/redis-1",
        "author": "Platform team",
        "timestamp": "2026-12-01T00:00:00Z",
        "statements": list(statements),
        **extra,
    }


def _statement(
    vuln: str = "CVE-2026-5450",
    status: str = "not_affected",
    product: str = OCI,
    subcomponents: list[str] | None = None,
    **extra: Any,
) -> dict[str, Any]:
    entry: dict[str, Any] = {"@id": product}
    if subcomponents is not None:
        entry["subcomponents"] = [{"@id": s} for s in subcomponents]
    out = {
        "vulnerability": {"name": vuln},
        "products": [entry],
        "status": status,
        **extra,
    }
    if status == "not_affected" and "justification" not in extra:
        out["justification"] = "vulnerable_code_not_in_execute_path"
    return out


def _match(vid: str, purl: str = LIBC, severity: str = "Critical") -> dict[str, Any]:
    return {
        "vulnerability": {
            "id": vid,
            "severity": severity,
            "fix": {"state": "wont-fix"},
        },
        "artifact": {"name": "libc6", "version": "2.36-9", "type": "deb", "purl": purl},
    }


GRYPE = {
    "matches": [
        _match("CVE-2026-5450"),
        _match("CVE-2026-5450", "pkg:deb/debian/libc-bin@2.36-9"),
        {
            **_match("GHSA-xxxx-yyyy-zzzz", "pkg:gem/rack@2.0", "High"),
            "relatedVulnerabilities": [{"id": "CVE-2025-9999"}],
        },
    ]
}


def _analyze(
    *docs: dict[str, Any],
    attested: list[dict[str, Any]] | Exception | None = None,
    gaps: list[str] | None = None,
    digest: str | None = DIGEST,
) -> dict[str, Any]:
    tools = FakeToolRunner(
        scan_vulnerabilities=GRYPE,
        verified_attestations=attested if attested is not None else [],
        attestation_gaps=gaps or [],
    )
    ctx = AnalysisContext(
        image=IMAGE,
        inspector=FakeImageInspector(digest=digest),
        tools=tools,
        vex_documents=tuple(
            VexDocument("file", f"vex{i}.json", d) for i, d in enumerate(docs)
        ),
    )
    analyzer = CveAnalyzer()
    report = analyzer.analyze(ctx)
    analyzer.validate(report)
    return report


# ---------------------------------------------------------------------- analyzer


def test_without_vex_nothing_is_set_aside() -> None:
    report = _analyze()
    assert report["suppressed"] == [] and report["suppressed_count"] == 0
    assert "vex" not in report
    assert report["critical_count"] == 2


def test_not_affected_sets_a_finding_aside_with_its_reason() -> None:
    report = _analyze(_doc(_statement()))
    assert report["suppressed_count"] == 2
    assert report["critical_count"] == 0 and report["vulnerability_count"] == 1
    entry = report["suppressed"][0]
    assert entry["VexStatus"] == "not_affected"
    assert entry["VexJustification"] == "vulnerable_code_not_in_execute_path"
    assert entry["VexSource"] == "file"
    assert entry["VexDocument"] == "https://example.org/vex/redis-1"
    assert entry["VexAuthor"] == "Platform team"
    assert entry["VexTimestamp"] == "2026-12-01T00:00:00Z"
    (document,) = report["vex"]["documents"]
    assert document["source"] == "file" and document["digest"].startswith("sha256:")
    assert CveAnalyzer.inputs_of(report, {}) == {"vex": report["vex"]["documents"]}


def test_a_subcomponent_narrows_the_statement_to_one_package() -> None:
    report = _analyze(_doc(_statement(subcomponents=["pkg:deb/debian/libc6"])))
    assert [v["PkgName"] for v in report["suppressed"]] == ["libc6"]
    assert report["suppressed"][0]["Purl"] == LIBC
    assert report["critical_count"] == 1


def test_affected_annotates_without_setting_aside() -> None:
    report = _analyze(_doc(_statement(status="affected", action_statement="Upgrade")))
    assert report["suppressed_count"] == 0
    assert report["vulnerabilities"][0]["VexStatus"] == "affected"
    assert report["vulnerabilities"][0]["VexAction"] == "Upgrade"


def test_the_latest_statement_wins() -> None:
    older = _statement(timestamp="2026-01-01T00:00:00Z")
    newer = _statement(status="under_investigation", timestamp="2026-06-01T00:00:00Z")
    report = _analyze(_doc(newer, older))
    assert report["suppressed_count"] == 0
    assert report["vulnerabilities"][0]["VexStatus"] == "under_investigation"


def test_an_alias_of_the_finding_matches() -> None:
    statement = _statement("CVE-2025-9999", product="pkg:gem/rack")
    report = _analyze(_doc(statement))
    assert [v["VulnerabilityID"] for v in report["suppressed"]] == [
        "GHSA-xxxx-yyyy-zzzz"
    ]


@pytest.mark.parametrize(
    "product",
    [
        "pkg:oci/nginx?repository_url=docker.io/library/nginx",
        "pkg:oci/redis?repository_url=quay.io/library/redis",
        "pkg:oci/redis@sha256:" + "b" * 64,
    ],
)
def test_a_statement_on_another_image_does_not_apply(product: str) -> None:
    assert _analyze(_doc(_statement(product=product)))["suppressed_count"] == 0


def test_a_statement_on_this_digest_applies() -> None:
    product = f"pkg:oci/redis@{DIGEST.replace(':', '%3A')}"
    assert _analyze(_doc(_statement(product=product)))["suppressed_count"] == 2


def test_a_verified_attestation_sets_aside() -> None:
    attested = [{"predicateType": PREDICATE_TYPE, "predicate": _doc(_statement())}]
    report = _analyze(attested=attested, gaps=["signer x: no attestation"])
    assert report["suppressed"][0]["VexSource"] == "attestation"
    assert report["vex"]["documents"][0]["origin"] == DIGEST
    assert report["vex"]["gaps"] == ["signer x: no attestation"]


def test_a_malformed_attestation_is_a_gap() -> None:
    report = _analyze(attested=[{"predicate": {"statements": []}}])
    assert report["suppressed_count"] == 0
    assert report["vex"]["gaps"][0].startswith("OpenVEX attestation ignored: ")


def test_rules_read_what_was_set_aside() -> None:
    report = _analyze(_doc(_statement()))
    rules = [
        {
            "provider": "cve",
            "criterion": "vex-suppressed",
            "slug": "attested-only",
            "options": {"where": 'v.VexSource != "attestation"'},
        },
        {
            "provider": "cve",
            "criterion": "vex-suppressed",
            "slug": "recent",
            "options": {"where": "days_until(v.VexTimestamp) < -36500"},
        },
        {
            "provider": "cve",
            "criterion": "cve-count",
            "slug": "critical",
            "options": {"level": "critical"},
        },
    ]
    out = evaluate_rules(
        {"request": {"analyzers": ["cve"]}, "results": {"cve": report}},
        {"rules": rules},
    )
    status = {r["slug"]: r["status"] for r in out["rules"]}
    assert status == {
        "attested-only": "failed",
        "recent": "passed",
        "critical": "passed",
    }


# ---------------------------------------------------------------------- domain


@pytest.mark.parametrize(
    ("body", "error"),
    [
        ([], "JSON object"),
        ({"@context": "https://example.org"}, "@context"),
        ({"@context": PREDICATE_TYPE, "statements": {}}, "statements is not a list"),
        ({"@context": PREDICATE_TYPE, "statements": ["x"]}, "is not an object"),
        ({"@context": PREDICATE_TYPE, "statements": [{"status": "maybe"}]}, "status"),
        (
            {"@context": PREDICATE_TYPE, "statements": [{"status": "fixed"}]},
            "names no vulnerability",
        ),
    ],
)
def test_check_document_refuses(body: Any, error: str) -> None:
    with pytest.raises(VexError, match=error):
        check_document(body)


def test_parse_purl() -> None:
    purl = parse_purl(
        "pkg:oci/redis@sha256%3Aab?repository_url=docker.io/library/redis"
    )
    assert purl and (purl.type, purl.name, purl.version) == (
        "oci",
        "redis",
        "sha256:ab",
    )
    assert purl.qualifiers["repository_url"] == "docker.io/library/redis"
    deb = parse_purl("pkg:deb/debian/libc6@2.36#sub")
    assert deb and (deb.namespace, deb.name, deb.version) == ("debian", "libc6", "2.36")
    for bad in (None, "redis", "pkg:oci"):
        assert parse_purl(bad) is None


def test_openvex_0_0_shapes_and_unknown_products() -> None:
    body = {
        "@context": "https://openvex.dev/ns",
        "statements": [
            {
                "vulnerability": "cve-2026-5450",
                "products": [OCI, "not a purl", 3],
                "subcomponents": ["pkg:deb/debian/libc6@2.36-9"],
                "status": "fixed",
            }
        ],
    }
    check_document(body)
    (statement,) = statements_of(VexDocument("file", "x", body))
    image = Image("docker.io", "library/redis")
    assert statement.timestamp == ""
    assert decide([statement], image, ["CVE-2026-5450"], parse_purl(LIBC))
    assert not decide([statement], image, ["CVE-2026-5450"], None)
    assert not decide(
        [statement], image, ["CVE-2026-5450"], parse_purl("pkg:deb/debian/libc6@2.37")
    )
    assert statement.fields()["VexDocument"] == "x"


def test_attested_documents_gaps() -> None:
    tools = FakeToolRunner()
    by_digest = ImageReference("docker.io", "library/redis", DIGEST)

    class _Broken(FakeImageInspector):
        def get_digest(self, reference: str) -> str | None:
            raise RegistryError("down")

    assert (
        attested_documents(IMAGE, _Broken(), tools).gaps[0].startswith("subject digest")
    )
    assert attested_documents(IMAGE, FakeImageInspector(digest=None), tools).gaps
    failing = FakeToolRunner(verified_attestations=ToolError("cosign"))
    found = attested_documents(by_digest, FakeImageInspector(), failing)
    assert found.digest == DIGEST and "verification failed" in found.gaps[0]


# ---------------------------------------------------------------------- CLI


def test_cli_refuses_a_file_that_is_not_openvex(tmp_path: Path) -> None:
    from regis.adapters.driving.cli.commands.analyze import _load_vex

    good = tmp_path / "good.json"
    good.write_text(json.dumps(_doc(_statement())), encoding="utf-8")
    (document,) = _load_vex((good,))
    assert (document.source, document.origin) == ("file", str(good))
    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    import click

    with pytest.raises(click.ClickException, match="not an OpenVEX document"):
        _load_vex((bad,))


def test_cli_lists_the_option() -> None:
    from regis.adapters.driving.cli.cli import main

    result = CliRunner().invoke(main, ["analyze", "--help"])
    assert "--vex" in result.output


def test_reports_show_what_was_set_aside() -> None:
    from regis.adapters.driven.report.html import render_html_single
    from regis.utils.report import _render_markdown

    result = _analyze(_doc(_statement()))
    result["suppressed"].append("not a mapping")
    md = _render_markdown({"request": {}, "results": {"cve": result}})
    assert "**Set aside by OpenVEX (2):**" in md
    assert (
        "- CVE-2026-5450 in libc6: not_affected "
        "(vulnerable_code_not_in_execute_path), from file" in md
    )
    result["suppressed"].pop()
    report = {
        "request": {"registry": "r", "repository": "x", "tag": "1"},
        "results": {"cve": result},
        "playbooks": [],
    }
    assert "<h3>Set aside by OpenVEX</h3>" in render_html_single(report)
