"""Popularity analyzer — fetches Docker Hub statistics."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import requests

from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.context import AnalysisContext
from regis.core.domain.telemetry import SERVICE, report_failure

logger = logging.getLogger(__name__)

_DOCKERHUB_API = "https://hub.docker.com/v2/repositories"


class PopularityAnalyzer(BaseAnalyzer):
    """Fetch download count, star count, and metadata from Docker Hub."""

    name = "popularity"
    schema_file = "analyzer/popularity.schema.json"

    def analyze(self, ctx: AnalysisContext) -> dict[str, Any]:
        upstream = ctx.upstream()
        provenance = upstream.fields()
        if upstream.image is not None and not upstream.on_docker_hub:
            # Docker Hub knows nothing of a project published elsewhere.
            logger.info("Upstream %s is not on Docker Hub", upstream.reference)
            return {**self._empty(upstream.image.repository), **provenance}
        repository = (
            upstream.image.repository
            if upstream.image is not None
            else ctx.image.repository
        )
        url = f"{_DOCKERHUB_API}/{repository}"
        logger.debug("Fetching Docker Hub stats: %s", url)

        try:
            resp = requests.get(url, timeout=10)
            if resp.status_code != 200:
                logger.info("Docker Hub returned %d for %s", resp.status_code, url)
                if resp.status_code != 404:  # 404: a repository it does not hold
                    report_failure(SERVICE, "Docker Hub")
                return {**self._empty(repository), **provenance}
            data = resp.json()
        except Exception:
            report_failure(SERVICE, "Docker Hub")
            logger.debug("Docker Hub request failed", exc_info=True)
            return {**self._empty(repository), **provenance}

        return {
            "analyzer": self.name,
            "repository": repository,
            "available": True,
            "pull_count": data.get("pull_count", 0),
            "star_count": data.get("star_count", 0),
            "description": data.get("description", ""),
            "date_registered": data.get("date_registered"),
            "is_official": repository.startswith("library/"),
            "source": {
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                **(
                    {"built_at": data["last_updated"]}
                    if data.get("last_updated")
                    else {}
                ),
            },
            **provenance,
        }

    def _empty(self, repository: str) -> dict[str, Any]:
        return {
            "analyzer": self.name,
            "repository": repository,
            "available": False,
            "pull_count": None,
            "star_count": None,
            "description": None,
            "date_registered": None,
            "is_official": repository.startswith("library/"),
        }
