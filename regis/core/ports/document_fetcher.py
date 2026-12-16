"""DocumentFetcher port — reads one JSON document over HTTP for the document analyzer."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FetchedDocument:
    """A parsed JSON body and the headers that identify its version."""

    body: Any
    etag: str | None = None
    last_modified: str | None = None


class DocumentFetcher(ABC):
    """Fetch a JSON document. Raises ``AnalyzerError`` when it cannot be read."""

    @abstractmethod
    def fetch(
        self, url: str, *, headers: dict[str, str], timeout: float
    ) -> FetchedDocument:
        """Return the document at ``url``; any status but 200 or a non-JSON body raises."""
