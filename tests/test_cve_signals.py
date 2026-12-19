"""The CVE triage view shown in the HTML and Markdown reports (#906)."""

from __future__ import annotations

from regis.adapters.driven.report.html import render_html_single
from regis.core.domain.analyzers.cve import CveAnalyzer
from regis.core.domain.context import AnalysisContext
from regis.core.domain.cve_signals import cve_signals, without_cve_id
from regis.core.model.image_reference import ImageReference
from regis.utils.report import _render_markdown
from tests.fakes import FakeImageInspector, FakeToolRunner


def _vuln(vid, pkg, **extra):
    return {"VulnerabilityID": vid, "PkgName": pkg, **extra}


RESULT = {
    "targets": [
        {
            "Target": "deb",
            "Vulnerabilities": [
                _vuln("CVE-2026-5450", "libc6", FixState="wont-fix", EPSS=0.005),
                _vuln("CVE-2026-5450", "libc-bin", FixState="wont-fix", EPSS=0.005),
                _vuln(
                    "CVE-2024-3094",
                    "xz-utils",
                    FixState="fixed",
                    KnownExploited=True,
                    KEVDateAdded="2024-04-01",
                    EPSS=0.86,
                    EPSSPercentile=0.99,
                ),
                _vuln("CVE-2025-1", "zlib", Fixed=True),
                _vuln("CVE-2025-2", "curl", FixState="weird"),
                _vuln("CVE-2025-3", "bash", KnownExploited=True, EPSS=True),
                "not a mapping",
            ],
        },
        {
            "Target": "gem",
            "Vulnerabilities": [
                _vuln("GHSA-5hrj-7fc3-cmx9", "rack", FixState="not-fixed"),
                _vuln("GHSA-5hrj-7fc3-cmx9", "rack-test", FixState="not-fixed"),
            ],
        },
        "not a mapping",
    ]
}


def test_signals_count_states_and_list_what_matters() -> None:
    s = cve_signals(RESULT)
    assert s.fix_states == {"fixed": 2, "not-fixed": 2, "wont-fix": 2, "unknown": 2}
    assert s.known_exploited == [
        {"id": "CVE-2024-3094", "package": "xz-utils", "date_added": "2024-04-01"},
        {"id": "CVE-2025-3", "package": "bash", "date_added": ""},
    ]
    assert [e["id"] for e in s.top_epss] == [
        "CVE-2024-3094",
        "CVE-2026-5450",
        "CVE-2026-5450",
    ]
    assert s.without_cve_id == ["GHSA-5hrj-7fc3-cmx9"]
    assert not s.empty
    assert cve_signals({}).empty


def test_without_cve_id() -> None:
    assert without_cve_id("GHSA-x")
    assert not without_cve_id("cve-2024-1")


def test_markdown_shows_the_triage_view() -> None:
    md = _render_markdown({"request": {}, "results": {"cve": RESULT}})
    assert "## Vulnerability triage" in md
    assert "| wont-fix | 2 |" in md
    assert "- CVE-2024-3094 in xz-utils, listed 2024-04-01" in md
    assert "- CVE-2025-3 in bash\n" in md
    assert "CVE-2024-3094 in xz-utils: 86.0% (percentile 99%)" in md
    assert "CVE-2026-5450 in libc6: 0.5%\n" in md
    assert (
        "**Without a CVE identifier (1), never in CISA KEV:** GHSA-5hrj-7fc3-cmx9" in md
    )


def test_markdown_without_kev_or_cve_says_so() -> None:
    quiet = {"targets": [{"Vulnerabilities": [_vuln("CVE-1", "a", FixState="fixed")]}]}
    md = _render_markdown({"request": {}, "results": {"cve": quiet}})
    assert "**Known exploited (CISA KEV):** none." in md
    assert "EPSS" not in md
    assert "Without a CVE identifier" not in md
    for cve in ({}, {"error": {"type": "tool"}}, {"targets": []}):
        assert "triage" not in _render_markdown(
            {"request": {}, "results": {"cve": cve}}
        )


def test_html_shows_the_triage_view_and_every_column() -> None:
    # A validated report holds mappings only: the generic renderer needs them.
    targets = [
        {
            **t,
            "Vulnerabilities": [v for v in t["Vulnerabilities"] if isinstance(v, dict)],
        }
        for t in RESULT["targets"]
        if isinstance(t, dict)
    ]
    report = {
        "request": {"registry": "r", "repository": "x", "tag": "1"},
        "results": {"cve": {"analyzer": "cve", "targets": targets}},
        "playbooks": [],
    }
    html = render_html_single(report)
    assert 'id="cve-triage"' in html
    assert "86.0&nbsp;%" in html and "99&nbsp;%" in html
    assert "GHSA-5hrj-7fc3-cmx9" in html
    # The first vulnerability has no KEVDateAdded: the column is still there.
    assert "<th>KEVDateAdded</th>" in html
    quiet = {**report, "results": {"cve": {"analyzer": "cve", "targets": []}}}
    assert 'id="cve-triage"' not in render_html_single(quiet)
    none_kev = {
        **report,
        "results": {
            "cve": {"targets": [{"Vulnerabilities": [_vuln("CVE-1", "a", EPSS=0.1)]}]}
        },
    }
    assert '<p class="muted">None.</p>' in render_html_single(none_kev)


def test_the_analyzer_counts_advisories_without_a_cve_id() -> None:
    match = lambda vid, pkg: {  # noqa: E731
        "vulnerability": {"id": vid, "severity": "High", "fix": {"state": "not-fixed"}},
        "artifact": {"name": pkg, "version": "1", "type": "gem"},
    }
    grype = {
        "matches": [
            match("GHSA-a", "rack"),
            match("GHSA-a", "rack-test"),
            match("CVE-2024-1", "rack"),
            match("", "x"),
        ]
    }
    ctx = AnalysisContext(
        image=ImageReference(registry="docker.io", repository="r", tag="1"),
        inspector=FakeImageInspector(),
        tools=FakeToolRunner(scan_vulnerabilities=grype),
    )
    analyzer = CveAnalyzer()
    report = analyzer.analyze(ctx)
    analyzer.validate(report)
    assert report["without_cve_id_count"] == 1
