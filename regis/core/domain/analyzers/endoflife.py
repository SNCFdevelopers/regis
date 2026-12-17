"""End-of-life analyzer — fetches lifecycle data from endoflife.date."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping, Sequence
from datetime import date, datetime, timezone
from typing import Any

import requests

from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.analyzers.labels import analyzer_labels, image_declarations
from regis.core.domain.context import AnalysisContext

logger = logging.getLogger(__name__)

_EOL_API = "https://endoflife.date/api"

# Known mappings from Docker image names to endoflife.date product slugs.
# When not in this map, the analyzer tries the image short name directly.
_IMAGE_TO_PRODUCT: dict[str, str] = {
    "nginx": "nginx",
    "node": "nodejs",
    "python": "python",
    "golang": "go",
    "ruby": "ruby",
    "php": "php",
    "postgres": "postgresql",
    "mysql": "mysql",
    "mariadb": "mariadb",
    "redis": "redis",
    "mongo": "mongodb",
    "elasticsearch": "elasticsearch",
    "traefik": "traefik",
    "haproxy": "haproxy",
    "httpd": "apache-http-server",
    "alpine": "alpine",
    "ubuntu": "ubuntu",
    "debian": "debian",
    "amazoncorretto": "amazon-corretto",
    "eclipse-temurin": "eclipse-temurin",
    "rust": "rust",
    "dotnet/sdk": "dotnet",
    "dotnet/runtime": "dotnet",
    "openjdk": "java",
    "gradle": "gradle",
    "maven": "maven",
    "tomcat": "tomcat",
    "rabbitmq": "rabbitmq",
    "memcached": "memcached",
    "consul": "consul",
    "vault": "hashicorp-vault",
    "gitlab/gitlab-ce": "gitlab",
    "gitlab/gitlab-ee": "gitlab",
    "jenkins/jenkins": "jenkins",
    "nextcloud": "nextcloud",
    "wordpress": "wordpress",
    "drupal": "drupal",
    "ghost": "ghost",
}


def _image_to_product(repository: str) -> str:
    """Map a Docker image repository to an endoflife.date product slug.

    Tries the full repository minus ``library/``, then the short image name.
    """
    # Strip "library/" prefix for official images.
    name = repository.removeprefix("library/")

    if name in _IMAGE_TO_PRODUCT:
        return _IMAGE_TO_PRODUCT[name]

    # Try just the short image name (last path segment).
    short = name.rsplit("/", 1)[-1]
    if short in _IMAGE_TO_PRODUCT:
        return _IMAGE_TO_PRODUCT[short]

    # Fallback: use the short name as the product slug directly.
    return short


def _extract_version(tag: str) -> str | None:
    """Extract a major.minor version prefix from a tag.

    Examples:
        ``3.19.1`` → ``3.19``
        ``1.27-alpine`` → ``1.27``
        ``22.04`` → ``22.04``
        ``latest`` → ``None``
    """
    match = re.match(r"v?(\d+(?:\.\d+)?)", tag)
    if match:
        return match.group(1)
    return None


def _fetch_cycles(product: str) -> list[dict[str, Any]] | None:
    """Fetch all release cycles for a product from endoflife.date."""
    url = f"{_EOL_API}/{product}.json"
    logger.debug("Fetching EOL data: %s", url)
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            return resp.json()  # type: ignore[no-any-return]
        logger.info("endoflife.date returned %d for %s", resp.status_code, url)
    except Exception:
        logger.debug("endoflife.date request failed", exc_info=True)
    return None


def _match_cycle(
    version: str,
    cycles: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Find the best matching cycle for a version string."""
    for cycle in cycles:
        cycle_id = str(cycle.get("cycle", ""))
        if cycle_id == version:
            return cycle
    # Try matching just major version.
    major = version.split(".")[0]
    for cycle in cycles:
        cycle_id = str(cycle.get("cycle", ""))
        if cycle_id == major:
            return cycle
    return None


# The shapes of schemas/meta/analyzers/endoflife.schema.json, applied to labels too:
# --meta is validated by the metadata analyzer, a label only here.
_FIELD_PATTERNS = {
    "product": re.compile(r"^[a-z0-9][a-z0-9.+-]*$"),
    "version": re.compile(r"^[0-9A-Za-z][0-9A-Za-z.+-]*$"),
}


def _declared(
    field: str,
    inputs: Mapping[str, Any],
    declared: Sequence[tuple[str, Mapping[str, str]]],
) -> tuple[str | None, str | None]:
    """Return *field* and its source: ``meta``, then each of *declared* in order.

    *declared* pairs a source name with the fields it gives: ``annotation`` (the
    operator, stamped on the manifest), then ``label`` (the producer). ``(None, None)``
    when none declares it. An image value of the wrong shape is ignored and logged;
    a ``--meta`` value is the metadata analyzer's to refuse.
    """
    value = inputs.get(field)
    if isinstance(value, str) and value:
        return value, "meta"
    for source, fields in declared:
        candidate = fields.get(field)
        if not candidate:
            continue
        if _FIELD_PATTERNS[field].match(candidate):
            return candidate, source
        logger.info(
            "Ignoring the %s io.regis.endoflife.%s=%r: not a valid value",
            source,
            field,
            candidate,
        )
    return None, None


def _is_eol(eol_value: Any, today: date) -> bool | None:
    """Whether a cycle's ``eol`` field means end-of-life on *today*.

    endoflife.date gives ``false``, ``true`` or the end-of-life date: a date is
    end-of-life only once it has passed. A string that is not a date keeps the
    cautious reading (end-of-life); ``None`` when the field is absent.
    """
    if eol_value is None:
        return None
    if isinstance(eol_value, str):
        try:
            return date.fromisoformat(eol_value) <= today
        except ValueError:
            return True
    return bool(eol_value)


class EndOfLifeAnalyzer(BaseAnalyzer):
    """Check end-of-life status for the image product via endoflife.date."""

    name = "endoflife"
    schema_file = "analyzer/endoflife.schema.json"
    meta_schema_file = "meta/analyzers/endoflife.schema.json"

    @classmethod
    def default_criteria(cls) -> list[dict[str, Any]]:
        return [
            {
                "slug": "product-not-self-declared",
                "description": "The end-of-life product is not named by the image's own label.",
                "level": "warning",
                "tags": ["endoflife"],
                "params": {},
                # A producer's label can name a product endoflife.date does not know,
                # and so dodge the check: a playbook that trusts only the operator
                # raises this criterion's level. A manifest annotation is the
                # operator's (stamped through knock): it passes.
                "condition": {
                    "!=": [{"var": "results.endoflife.product_source"}, "label"]
                },
                "messages": {
                    "pass": "The product checked is named by the operator or guessed from the image name.",  # nosec B105
                    "fail": "The product checked (${results.endoflife.product}) is named by the image's own label io.regis.endoflife.product.",
                },
            }
        ]

    def analyze(self, ctx: AnalysisContext) -> dict[str, Any]:
        """Fetch lifecycle data and match against the image tag."""
        repository = ctx.image.repository
        tag = ctx.image.tag
        inputs = ctx.inputs(self.name)
        # The image is read only when --meta leaves a field to declare.
        declared: list[tuple[str, Mapping[str, str]]] = []
        if not all(
            isinstance(inputs.get(f), str) and inputs.get(f) for f in _FIELD_PATTERNS
        ):
            image = image_declarations(ctx.inspector, tag)
            declared = [
                ("annotation", analyzer_labels(image.annotations, self.name)),
                ("label", analyzer_labels(image.labels, self.name)),
            ]

        product, product_source = _declared("product", inputs, declared)
        if product is None:
            product, product_source = _image_to_product(repository), "guess"
        version, version_source = _declared("version", inputs, declared)
        if version is None:
            version = _extract_version(tag)
            version_source = "guess" if version else None
        provenance = {
            "product_source": product_source,
            "version": version,
            "version_source": version_source,
        }
        cycles = _fetch_cycles(product)

        if cycles is None:
            return {
                "analyzer": self.name,
                "repository": repository,
                "product": product,
                **provenance,
                "product_found": False,
                "tag": tag,
                "matched_cycle": None,
                "is_eol": None,
                "active_cycles_count": None,
                "eol_cycles_count": None,
            }

        # Count active vs EOL cycles, as of today (a future EOL date is active).
        today = datetime.now(timezone.utc).date()
        active = [c for c in cycles if _is_eol(c.get("eol"), today) is False]
        eol = [c for c in cycles if _is_eol(c.get("eol"), today)]

        # Match the declared or guessed version to a cycle.
        matched = _match_cycle(version, cycles) if version else None

        matched_info: dict[str, Any] | None = None
        is_eol: bool | None = None

        if matched:
            eol_value = matched.get("eol")
            is_eol = _is_eol(eol_value, today)

            matched_info = {
                "cycle": str(matched.get("cycle", "")),
                "release_date": matched.get("releaseDate"),
                "eol": str(eol_value) if eol_value is not False else False,
                "latest": matched.get("latest"),
                "latest_release_date": matched.get("latestReleaseDate"),
                "lts": matched.get("lts", False),
            }

        return {
            "analyzer": self.name,
            "repository": repository,
            "product": product,
            **provenance,
            "product_found": True,
            "tag": tag,
            "matched_cycle": matched_info,
            "is_eol": is_eol,
            "active_cycles_count": len(active),
            "eol_cycles_count": len(eol),
        }
