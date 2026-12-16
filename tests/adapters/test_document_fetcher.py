"""RequestsDocumentFetcher fails closed on anything but a 200 JSON body."""

import pytest
import requests

from regis.adapters.driven.http.document_fetcher import RequestsDocumentFetcher
from regis.core.domain.errors import AnalyzerError


class _Resp:
    def __init__(self, status=200, body=None, headers=None):
        self.status_code, self._body, self.headers = status, body, headers or {}

    def json(self):
        if self._body is None:
            raise ValueError("not json")
        return self._body


def _fetch(monkeypatch, outcome):
    def get(url, headers, timeout, allow_redirects):
        assert allow_redirects is False
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(requests, "get", get)
    return RequestsDocumentFetcher().fetch(
        "https://a.test/d?key=k", headers={}, timeout=1
    )


def test_ok(monkeypatch):
    doc = _fetch(monkeypatch, _Resp(body={"a": 1}, headers={"ETag": '"1"'}))
    assert (doc.body, doc.etag) == ({"a": 1}, '"1"')


@pytest.mark.parametrize(
    ("outcome", "message"),
    [
        (_Resp(401, {}), "HTTP 401"),
        (_Resp(404, {}), "HTTP 404"),
        (_Resp(302, None, {"Location": "https://evil.test/"}), "HTTP 302"),
        (_Resp(200, None), "did not return JSON"),
        (requests.Timeout(), "Timeout"),
    ],
)
def test_errors_never_leak_the_query(monkeypatch, outcome, message):
    with pytest.raises(AnalyzerError, match=message) as exc:
        _fetch(monkeypatch, outcome)
    assert "key=k" not in str(exc.value)
