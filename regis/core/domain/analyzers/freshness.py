"""Freshness analyzer — checks how up-to-date the image tag is."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.context import AnalysisContext
from regis.core.domain.errors import RegistryError
from regis.core.domain.manifest import get_first_platform_config, get_image_config
from regis.core.ports.image_inspector import ImageInspector

logger = logging.getLogger(__name__)

# Reproducible builds (ko, Bazel/distroless, SOURCE_DATE_EPOCH=0) pin the config
# `created` field to the epoch on purpose, so it carries no age information.
# ponytail: anything before 1980 (ZIP epoch) counts as pinned; no real image predates it.
_PINNED_BEFORE = datetime(1980, 1, 1, tzinfo=timezone.utc)


def _read_created_date(
    inspector: ImageInspector, reference: str
) -> tuple[str | None, str | None]:
    """Return the creation date from an image config, and why it could not be read."""
    try:
        try:
            config = get_image_config(inspector, reference, "linux", "amd64")
        except RegistryError:
            # No linux/amd64 in the index (a single-platform arm64 build): the creation
            # date is not a per-architecture fact, any real platform's config carries it.
            config = get_first_platform_config(inspector, reference)
        return config.get("created"), None
    except Exception as exc:
        logger.debug("get_image_config failed for %s", reference, exc_info=True)
        return None, str(exc) or type(exc).__name__


def _get_created_date(inspector: ImageInspector, reference: str) -> str | None:
    """Extract the creation date from an image config using the domain helper."""
    return _read_created_date(inspector, reference)[0]


class FreshnessAnalyzer(BaseAnalyzer):
    """Compare the analyzed tag's creation date against the latest tag."""

    name = "freshness"
    schema_file = "analyzer/freshness.schema.json"

    @classmethod
    def default_criteria(cls) -> list[dict[str, Any]]:
        return [
            {
                "slug": "age",
                "description": "Image should be less than expected days old.",
                "level": "warning",
                "tags": ["freshness"],
                "params": {"max_days": 30},
                "condition": {
                    "or": [
                        {"var": "results.freshness.reproducible_build"},
                        {
                            "<": [
                                {"var": "results.freshness.age_days"},
                                {"var": "criterion.params.max_days"},
                            ]
                        },
                    ]
                },
                "messages": {
                    "pass": "Image is less than ${criterion.params.max_days} days old, or its build date is pinned (reproducible build).",  # nosec B105
                    "fail": "Image is older than ${criterion.params.max_days} days (${results.freshness.age_days} days).",
                },
            }
        ]

    def analyze(self, ctx: AnalysisContext) -> dict[str, Any]:
        repository = ctx.image.repository
        tag = ctx.image.tag

        # Get creation date for the analyzed tag.
        tag_created = _get_created_date(ctx.inspector, tag)

        # Get creation date for "latest": upstream's when the image is a copy, so a
        # mirror is compared with what the project released, not what was imported.
        upstream = ctx.upstream()
        provenance = upstream.fields()
        latest_created = None
        if upstream.image is not None:
            latest_created, error = _read_created_date(
                ctx.upstream_inspector(), "latest"
            )
            if error:
                # Docker Hub answers 429 to anonymous pulls past its quota: say so,
                # or a mirror looks neither fresh nor stale for no visible reason.
                provenance["upstream_gaps"] = [
                    *provenance.get("upstream_gaps", []),
                    f"upstream latest unreadable: {error.strip()[:300]}",
                ]
        elif tag != "latest":
            latest_created = _get_created_date(ctx.inspector, "latest")

        # Compute age and delta.
        age_days: int | None = None
        reproducible_build = False
        behind_days: int | None = None
        now = datetime.now(timezone.utc)

        if tag_created:
            try:
                tag_dt = datetime.fromisoformat(tag_created.replace("Z", "+00:00"))
                if tag_dt < _PINNED_BEFORE:
                    reproducible_build = True
                else:
                    age_days = (now - tag_dt).days
            except (ValueError, TypeError):
                pass

        if tag_created and latest_created:
            try:
                tag_dt = datetime.fromisoformat(tag_created.replace("Z", "+00:00"))
                latest_dt = datetime.fromisoformat(
                    latest_created.replace("Z", "+00:00")
                )
                behind_days = (latest_dt - tag_dt).days
                if behind_days < 0:
                    behind_days = 0
            except (ValueError, TypeError):
                pass

        return {
            "analyzer": self.name,
            "repository": repository,
            "tag": tag,
            "tag_created": tag_created,
            "latest_created": latest_created,
            "age_days": age_days,
            "behind_latest_days": behind_days,
            "reproducible_build": reproducible_build,
            "is_latest": (tag == "latest" and upstream.image is None)
            or behind_days == 0,
            **provenance,
        }
