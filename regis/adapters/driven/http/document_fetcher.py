"""RequestsDocumentFetcher — DocumentFetcher backed by ``requests``."""

from __future__ import annotations

import requests

from regis.core.domain.errors import AnalyzerError
from regis.core.ports.document_fetcher import DocumentFetcher, FetchedDocument


class RequestsDocumentFetcher(DocumentFetcher):
    """GET a JSON document, without following redirects.

    ``requests`` strips only ``Authorization`` on a cross-host redirect; a token
    in any other header (``auth.header``) would follow a 30x to another host.
    A redirect is therefore an error, like any status other than 200.
    """

    def fetch(
        self, url: str, *, headers: dict[str, str], timeout: float
    ) -> FetchedDocument:
        try:
            resp = requests.get(
                url, headers=headers, timeout=timeout, allow_redirects=False
            )
        except requests.RequestException as exc:
            raise AnalyzerError(
                f"cannot read {_host(url)}: {exc.__class__.__name__}"
            ) from exc
        if resp.status_code != 200:
            raise AnalyzerError(f"{_host(url)} answered HTTP {resp.status_code}")
        try:
            body = resp.json()
        except ValueError as exc:
            raise AnalyzerError(f"{_host(url)} did not return JSON") from exc
        return FetchedDocument(
            body, resp.headers.get("ETag"), resp.headers.get("Last-Modified")
        )


def _host(url: str) -> str:
    # The host only: a query string may carry something the report must not show.
    from urllib.parse import urlsplit

    return urlsplit(url).netloc
