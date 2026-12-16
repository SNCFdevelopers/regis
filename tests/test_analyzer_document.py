"""The document analyzer reads facts from external JSON documents (#911)."""

from datetime import date, timedelta

import pytest

from regis.core.domain.analyzers.document import (
    DocumentAnalyzer,
    expand_url,
    validate_sources,
)
from regis.core.domain.errors import AnalyzerError
from regis.core.domain.rules.evaluator import days_until, evaluate_rules
from regis.core.ports.document_fetcher import DocumentFetcher, FetchedDocument

TOKEN = "s3cr3t-token-value"
LIST = {
    "value": [
        {"fields": {"Product": "foo", "Major": "1", "Verdict": "unfavorable"}},
        {
            "fields": {
                "Product": "foo",
                "Major": "2",
                "Verdict": "favorable",
                "Expiry": "2099-01-01",
            }
        },
    ]
}
SOURCE = {
    "url": "https://graph.example.test/items?$filter=fields/Product eq '${metadata.product}'",
    "auth": {"header": "Authorization", "scheme": "Bearer", "env": "SRC_TOKEN"},
    "items": "value",
    "select": {"fields.Major": "${metadata.major}"},
    "facts": {"verdict": "fields.Verdict", "valid_until": "fields.Expiry"},
}


class _Fetcher(DocumentFetcher):
    def __init__(self, body=LIST, error=None):
        self.body, self.error, self.calls = body, error, []

    def fetch(self, url, *, headers, timeout):
        self.calls.append((url, headers, timeout))
        if self.error:
            raise self.error
        return FetchedDocument(self.body, etag='"v7"')


def _run(source=SOURCE, meta=None, fetcher=None):
    fetcher = fetcher or _Fetcher()
    analyzer = DocumentAnalyzer(
        {"approval": source}, meta or {"product": "foo", "major": "2"}, fetcher
    )
    report = analyzer.analyze()
    analyzer.validate(report)
    return report["sources"]["approval"], fetcher


def test_found_with_facts_and_token_kept_out_of_the_report(monkeypatch):
    monkeypatch.setenv("SRC_TOKEN", TOKEN)
    result, fetcher = _run()
    assert result["status"] == "found"
    assert result["facts"] == {"verdict": "favorable", "valid_until": "2099-01-01"}
    assert result["read"]["etag"] == '"v7"'
    url, headers, timeout = fetcher.calls[0]
    assert headers["Authorization"] == f"Bearer {TOKEN}"
    assert (
        "eq%20%27foo%27" not in url and "'foo'" in url
    )  # value encoded, quotes are the template's
    assert TOKEN not in str(result) and timeout == 30


@pytest.mark.parametrize(("major", "status"), [("3", "missing"), ("1", "found")])
def test_select_picks_the_major(monkeypatch, major, status):
    monkeypatch.setenv("SRC_TOKEN", TOKEN)
    result, _ = _run(meta={"product": "foo", "major": major})
    assert result["status"] == status


def test_two_candidates_are_ambiguous_without_facts(monkeypatch):
    monkeypatch.setenv("SRC_TOKEN", TOKEN)
    result, _ = _run({**SOURCE, "select": {"fields.Product": "foo"}})
    assert (result["status"], result["candidates"], result["facts"]) == (
        "ambiguous",
        2,
        {},
    )


def test_a_metadata_value_cannot_move_the_host():
    url = expand_url(
        "https://api.example.test/items/${metadata.p}", {"p": "evil.test/x?y#z"}
    )
    assert url == "https://api.example.test/items/evil.test%2Fx%3Fy%23z"
    with pytest.raises(AnalyzerError, match="host"):
        expand_url("https://${metadata.p}/items", {"p": "evil.test"})


def test_secret_query_is_dropped_from_the_report():
    result, _ = _run(
        {"url": "https://a.test/d?key=k", "facts": {"x": "x"}, "secret_query": True}
    )
    assert result["read"]["url"] == "https://a.test/d"


@pytest.mark.parametrize(
    ("source", "meta", "env", "message"),
    [
        (SOURCE, {"product": "foo", "major": "2"}, None, "SRC_TOKEN is not set"),
        (SOURCE, {"product": "foo"}, TOKEN, "--meta major"),
        (
            {**SOURCE, "items": "value.0"},
            {"product": "foo", "major": "2"},
            TOKEN,
            "not a list",
        ),
    ],
)
def test_errors(monkeypatch, source, meta, env, message):
    if env:
        monkeypatch.setenv("SRC_TOKEN", env)
    else:
        monkeypatch.delenv("SRC_TOKEN", raising=False)
    with pytest.raises(AnalyzerError, match=message):
        _run(source, meta)


def test_fetch_error_propagates(monkeypatch):
    monkeypatch.setenv("SRC_TOKEN", TOKEN)
    with pytest.raises(AnalyzerError, match="HTTP 404"):
        _run(fetcher=_Fetcher(error=AnalyzerError("a.test answered HTTP 404")))


def test_sources_file_is_validated():
    assert validate_sources(
        {"sources": {"a": {"url": "https://x", "facts": {"f": "f"}}}}
    )
    with pytest.raises(AnalyzerError, match="sources.a"):
        validate_sources({"sources": {"a": {"url": "ftp://x", "facts": {"f": "f"}}}})


def test_a_source_with_a_token_must_be_https():
    auth = {"header": "X-Api-Key", "env": "T"}
    https = {"url": "https://a.test/d", "facts": {"f": "f"}, "auth": auth}
    assert validate_sources({"sources": {"a": https}})
    with pytest.raises(AnalyzerError, match="url"):
        validate_sources({"sources": {"a": {**https, "url": "http://a.test/d"}}})
    # Without a token, plain http stays allowed.
    assert validate_sources(
        {"sources": {"a": {"url": "http://a.test/d", "facts": {"f": "f"}}}}
    )


def test_days_until():
    assert days_until((date.today() + timedelta(days=10)).isoformat()) == 10
    assert days_until("2026-01-01T00:00:00Z") is not None
    assert days_until("soon") is None and days_until(3) is None


def _rules(facts, status="found"):
    report = {
        "request": {"registry": "docker.io", "analyzers": ["document"]},
        "results": {
            "document": {"sources": {"approval": {"status": status, "facts": facts}}}
        },
    }
    rules = [
        {
            "provider": "document",
            "criterion": "document-found",
            "slug": "found",
            "options": {"source": "approval"},
        },
        {
            "provider": "document",
            "criterion": "fact-in-set",
            "slug": "verdict",
            "options": {
                "source": "approval",
                "fact": "verdict",
                "values": ["favorable"],
            },
        },
        {
            "provider": "document",
            "criterion": "fact-not-before",
            "slug": "expiry",
            "options": {"source": "approval", "fact": "valid_until", "margin_days": 30},
        },
    ]
    return {r["slug"]: r for r in evaluate_rules(report, {"rules": rules})["rules"]}


def test_each_assertion_has_its_own_reason():
    soon = (date.today() + timedelta(days=10)).isoformat()
    res = _rules({"verdict": "favorable", "valid_until": soon})
    assert (res["found"]["status"], res["verdict"]["status"]) == ("passed", "passed")
    assert res["expiry"]["status"] == "failed" and soon in res["expiry"]["message"]
    res = _rules({"verdict": "unfavorable", "valid_until": "2099-01-01"})
    assert (
        res["verdict"]["status"] == "failed"
        and "unfavorable" in res["verdict"]["message"]
    )


def test_missing_document_fails_and_its_facts_are_incomplete():
    res = _rules({}, status="missing")
    assert res["found"]["status"] == "failed" and "missing" in res["found"]["message"]
    assert res["verdict"]["status"] == "incomplete"


def test_unreadable_source_makes_every_rule_incomplete():
    report = {
        "request": {"registry": "docker.io", "analyzers": ["document"]},
        "results": {
            "document": {
                "analyzer": "document",
                "error": {"type": "analysis", "message": "x"},
            }
        },
    }
    rule = {
        "provider": "document",
        "criterion": "document-found",
        "slug": "f",
        "options": {"source": "approval"},
    }
    assert (
        evaluate_rules(report, {"rules": [rule]})["rules"][-1]["status"] == "incomplete"
    )


def test_cli_refuses_an_invalid_or_duplicate_source(tmp_path):
    import click

    from regis.adapters.driving.cli.commands.analyze import _load_sources

    good = tmp_path / "a.yaml"
    good.write_text("sources:\n  s:\n    url: https://a.test/d\n    facts: {f: f}\n")
    assert list(_load_sources((good,))) == ["s"]
    with pytest.raises(click.ClickException, match="declared twice"):
        _load_sources((good, good))
    bad = tmp_path / "b.yaml"
    bad.write_text("sources:\n  s:\n    url: https://a.test/d\n")
    with pytest.raises(click.ClickException, match="facts"):
        _load_sources((bad,))
