"""End-of-life analyzer — fetches lifecycle data from endoflife.date."""

from __future__ import annotations

import functools
import json
import logging
import re
from collections.abc import Mapping, Sequence
from datetime import date, datetime, timezone
from importlib import resources
from typing import Any

import jsonschema
import requests

from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.analyzers.labels import analyzer_labels, image_declarations
from regis.core.domain.context import AnalysisContext
from regis.core.domain.declarations import operator_declarations
from regis.core.domain.telemetry import SERVICE, report_failure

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
        if resp.status_code != 404:  # 404: a product it does not know
            report_failure(SERVICE, "endoflife.date")
    except Exception:
        report_failure(SERVICE, "endoflife.date")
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


@functools.cache
def _field_schemas() -> dict[str, Any]:
    """Return the schema of each input field, from ``meta/analyzers/endoflife.schema.json``."""
    ref = resources.files("regis.schemas").joinpath(EndOfLifeAnalyzer.meta_schema_file)
    fragment = json.loads(ref.read_text(encoding="utf-8"))
    return dict(fragment.get("properties", {}))


#: Sources that are the image's own word, the producer's: a rule that trusts only
#: the operator refuses them.
_IMAGE_SOURCES = ("annotation", "label")

#: The fields this analyzer reads, in the order it resolves them.
_FIELDS = ("product", "version")


def _declared(
    field: str,
    sources: Sequence[tuple[str, Mapping[str, Any]]],
    rejected: list[dict[str, str]],
) -> tuple[str | None, str | None]:
    """Return *field* and the first of *sources* that gives a valid value for it.

    *sources* pairs a source name with the fields it gives, in precedence order:
    ``meta``, ``attestation`` (both the operator's), then ``annotation`` and
    ``label`` (both the producer's, ADR local/0023). Every source is checked
    against the field's input schema, ``--meta`` included: a value that fails is
    never used, and is appended to *rejected*. ``(None, None)`` when no source
    gives a valid value.
    """
    schema = _field_schemas().get(field, {})
    for source, fields in sources:
        candidate = fields.get(field)
        if candidate is None or candidate == "":
            continue
        error = next(
            iter(jsonschema.Draft202012Validator(schema).iter_errors(candidate)), None
        )
        if error is None:
            return str(candidate), source
        logger.info("Ignoring %s endoflife.%s: %s", source, field, error.message)
        rejected.append({"source": source, "field": field, "error": error.message})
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
                "description": "The end-of-life product is not named by the image itself.",
                "level": "warning",
                "tags": ["endoflife"],
                "params": {},
                # A producer can name, through a label or a manifest annotation, a
                # product endoflife.date does not know, and so dodge the check
                # (ADR local/0023: an annotation is the producer's word too). A
                # playbook that trusts only the operator raises this level.
                "condition": '!(results.endoflife.product_source in ["annotation", "label"])',
                "messages": {
                    "pass": "The product checked is named by the operator or guessed from the image name.",  # nosec B105
                    "fail": "The product checked (${results.endoflife.product}) is named by the image itself (${results.endoflife.product_source} io.regis.endoflife.product).",
                },
            },
            {
                "slug": "version-not-self-declared",
                "description": "The end-of-life version is not named by the image itself.",
                "level": "warning",
                "tags": ["endoflife"],
                "params": {},
                # A label io.regis.endoflife.version=22 on a Node 14 image matches a
                # supported cycle: the simplest way around the check.
                "condition": '!(results.endoflife.version_source in ["annotation", "label"])',
                "messages": {
                    "pass": "The version checked is named by the operator or guessed from the tag.",  # nosec B105
                    "fail": "The version checked (${results.endoflife.version}) is named by the image itself (${results.endoflife.version_source} io.regis.endoflife.version).",
                },
            },
        ]

    @classmethod
    def inputs_of(
        cls, report: dict[str, Any], declared: Mapping[str, Any]
    ) -> Mapping[str, Any] | None:
        """Return the product and version checked, and where each came from.

        They may come from ``--meta``, the declarations attestation, an annotation,
        a label or a guess: the report says which, so that is what is digested. A
        result without them (an error stub) falls back on the ``--meta`` values.
        """
        if "product" not in report:
            return super().inputs_of(report, declared)
        return {
            key: report.get(key)
            for key in ("product", "product_source", "version", "version_source")
        }

    def analyze(self, ctx: AnalysisContext) -> dict[str, Any]:
        """Fetch lifecycle data and match against the image tag."""
        repository = ctx.image.repository
        tag = ctx.image.tag
        inputs = ctx.inputs(self.name)
        sources: list[tuple[str, Mapping[str, Any]]] = [("meta", inputs)]
        rejected: list[dict[str, str]] = []
        gaps: list[str] = []

        def missing() -> bool:
            return any(_declared(f, sources, [])[0] is None for f in _FIELDS)

        # Each source is read only when the ones before it leave a field to declare.
        if missing():
            declarations = operator_declarations(ctx.image, ctx.inspector, ctx.tools)
            gaps.extend(declarations.gaps)
            sources.append(("attestation", declarations.inputs(self.name)))
        if missing():
            image = image_declarations(ctx.inspector, tag)
            sources += [
                ("annotation", analyzer_labels(image.annotations, self.name)),
                ("label", analyzer_labels(image.labels, self.name)),
            ]

        product, product_source = _declared("product", sources, rejected)
        upstream: dict[str, Any] = {}
        if product is None:
            # A mirror's path says little: the upstream knock signed names the
            # project, so the guess starts from it when it is known (#991).
            found = ctx.upstream()
            if found.image is not None:
                product = _image_to_product(found.image.repository)
                product_source = "upstream"
                upstream = found.fields()
            else:
                product, product_source = _image_to_product(repository), "guess"
                upstream = found.fields()
        version, version_source = _declared("version", sources, rejected)
        if version is None:
            version = _extract_version(tag)
            version_source = "guess" if version else None
        provenance = {
            "product_source": product_source,
            "version": version,
            "version_source": version_source,
            "rejected_inputs": rejected,
            "declaration_gaps": gaps,
            **upstream,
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
