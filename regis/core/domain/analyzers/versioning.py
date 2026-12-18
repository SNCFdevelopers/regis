"""Versioning analyzer — detects tag naming patterns (semver, calver, etc.)."""

from __future__ import annotations

import logging
import re
from typing import Any

import semver

from regis.core.domain.analyzers.base import AnalyzerError, BaseAnalyzer
from regis.core.domain.context import AnalysisContext

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Pattern classifiers — order matters (first match wins for each tag).
# ---------------------------------------------------------------------------

# CalVer patterns like 2024.01, 2024.01.15, 20240115
_CALVER_RE = re.compile(
    r"^v?(?:20\d{2})(?:[.\-](?:0[1-9]|1[0-2]))(?:[.\-](?:0[1-9]|[12]\d|3[01]))?$"
)

# Loose numeric versions like 1, 1.2, 1.2.3.4 (not strict semver)
_NUMERIC_RE = re.compile(r"^v?\d+(?:\.\d+)*$")

# Hash-like tags (hex strings ≥ 7 chars)
_HASH_RE = re.compile(r"^[0-9a-f]{7,}$")

# Known OS / distro variant tokens.  When all parts of a semver "prerelease"
# string consist of these tokens, the tag is classified as ``semver-variant``
# rather than ``semver-prerelease``.
_VARIANT_TOKENS: set[str] = {
    # Debian / Ubuntu code-names
    "alpine",
    "bookworm",
    "bullseye",
    "buster",
    "focal",
    "jammy",
    "jessie",
    "noble",
    "stretch",
    "trixie",
    "trusty",
    "wheezy",
    "xenial",
    # Generic qualifiers
    "slim",
    "fat",
    "full",
    "minimal",
    "lite",
    # Explicit OS names
    "linux",
    "ubuntu",
    "windows",
    "windowsservercore",
    "distroless",
    # C library variants
    "glibc",
    "musl",
    "uclibc",
    "gnu",
    # Runtime variants
    "cli",
    "fpm",
    "zts",
    "apache",
    "nginx",
    "httpd",
    # SDK/Tooling
    "sdk",
    "jre",
    "jdk",
    "runtime",
    # Build types
    "debug",
    "dev",
    "development",
    "prod",
    "production",
    # Other common
    "management",
    "server",
    "desktop",
    # RedHat UBI
    "ubi",
    "ubi8",
    "ubi9",
    "redhat",
    "rhel",
    "micro",
    "init",
}

# Regex that matches alpine3.20, alpine3.21, etc. as a single variant token.
_VARIANT_TOKEN_RE = re.compile(
    r"^(" + "|".join(re.escape(t) for t in _VARIANT_TOKENS) + r")(\d[\w.]*)?$"
)

# Semver + variant pattern:  1.88.0-slim-bookworm, v2.0.0-alpine3.21
# Captures (optional v prefix)(semver digits)-(variant suffix)
_SEMVER_VARIANT_RE = re.compile(r"^v?(\d+\.\d+\.\d+)-(.+)$")

# Partial version + variant: 1-glibc, 1.23-musl (not strict semver)
_NUMERIC_VARIANT_RE = re.compile(r"^v?\d+(?:\.\d+)*-(.+)$")

# True pre-release keywords only: -alpha, -beta, -rc (with optional numeric suffix)
_PRERELEASE_RE = re.compile(r"^(alpha|beta|rc)(?:\.?\d+(?:\.\d+)*)?$", re.IGNORECASE)


def _extract_variants(tag: str) -> list[str]:
    """Extract variant tokens from a tag string."""
    # Split by common separators (removed . to keep alpine3.18 intact)
    parts = re.split(r"[-_]", tag)
    # Filter parts that match known variant tokens
    found = []
    for part in parts:
        # Check against pure tokens
        if part in _VARIANT_TOKENS:
            found.append(part)
        # Check against combined tokens like alpine3.18
        elif _VARIANT_TOKEN_RE.match(part):
            found.append(part)
    return found


def _is_variant_suffix(suffix: str) -> bool:
    """Return True if *suffix* looks like an OS/distro variant, not a prerelease."""
    parts = suffix.split("-")
    return all(_VARIANT_TOKEN_RE.match(p) for p in parts)


def _classify_tag(tag: str) -> str:
    """Classify a single tag into a versioning pattern.

    Returns one of: ``semver``, ``semver-prerelease``, ``semver-variant``,
    ``calver``, ``numeric``, ``hash``, ``named``.
    """
    # Calendar versioning checked first — dates like 2024.12.25 are valid
    # semver too, but calver is the more specific classification.
    if _CALVER_RE.match(tag):
        return "calver"

    # Try strict semver.
    try:
        ver = semver.Version.parse(tag.lstrip("v"))
        if ver.prerelease:
            if _is_variant_suffix(ver.prerelease):
                return "semver-variant"
            if _PRERELEASE_RE.match(ver.prerelease):
                return "semver-prerelease"
            # Unknown suffix (e.g. 1.0.0-customfork) — treat as variant.
            return "semver-variant"
        return "semver"
    except ValueError:
        pass

    # Loose numeric (e.g. "1.2" or "8").
    if _NUMERIC_RE.match(tag):
        return "numeric"

    # Partial version + variant suffix (e.g. "1-glibc", "1.23-musl").
    m = _NUMERIC_VARIANT_RE.match(tag)
    if m and _is_variant_suffix(m.group(1)):
        return "numeric-variant"

    # Git commit hashes.
    if _HASH_RE.match(tag):
        return "hash"

    # Everything else is a named tag (latest, alpine, bookworm, …).
    return "named"


class VersioningAnalyzer(BaseAnalyzer):
    """Detect tag naming conventions and identify semver adoption."""

    name = "versioning"
    schema_file = "analyzer/versioning.schema.json"

    def analyze(
        self,
        ctx: AnalysisContext,
    ) -> dict[str, Any]:
        """Classify all tags and summarize versioning patterns."""
        repository = ctx.image.repository
        tag = ctx.image.tag
        # A mirror lists the tags its importer chose: the project's tagging scheme
        # is read upstream when the image is a known copy.
        upstream = ctx.upstream()
        try:
            tags = ctx.upstream_inspector().list_tags()
        except Exception as e:
            msg = f"Failed to list tags: {e}"
            logger.error(msg)
            raise AnalyzerError(msg) from e

        # Classify every tag and extract variants.
        classifications: dict[str, list[str]] = {}
        variant_counts: dict[str, int] = {}
        variant_examples: dict[str, list[str]] = {}

        for t in tags:
            pattern = _classify_tag(t)
            classifications.setdefault(pattern, []).append(t)

            # Extract variants
            variants = _extract_variants(t)
            for v in variants:
                variant_counts[v] = variant_counts.get(v, 0) + 1
                variant_examples.setdefault(v, []).append(t)

        # Sort each bucket and compute stats.
        patterns: list[dict[str, Any]] = []
        for pattern_name in sorted(classifications):
            tag_list = sorted(classifications[pattern_name])
            patterns.append(
                {
                    "pattern": pattern_name,
                    "count": len(tag_list),
                    "percentage": (
                        round(len(tag_list) / len(tags) * 100, 1) if tags else 0
                    ),
                    "examples": tag_list[:10],
                }
            )

        # Determine the dominant pattern.
        dominant = (
            max(patterns, key=lambda p: p["count"])["pattern"]
            if patterns
            else "unknown"
        )

        # SemVer-specific summary: strict semver + variants + numeric aliases all count.
        # Numeric tags (1, 1.23) and numeric-variant tags (1-glibc) are floating
        # aliases that always point to a specific semver release.
        semver_count = (
            len(classifications.get("semver", []))
            + len(classifications.get("semver-prerelease", []))
            + len(classifications.get("semver-variant", []))
            + len(classifications.get("numeric", []))
            + len(classifications.get("numeric-variant", []))
        )
        semver_compliant = round(semver_count / len(tags) * 100, 1) if tags else 0

        current_pattern = _classify_tag(tag)

        # RepoTags == the full repository tag list (we already have it from tag ls).
        repo_tags = tags
        aliases = sorted(t for t in repo_tags if t != tag)

        # Release lines: only meaningful for floating/alias tags.
        release_lines: list[str] = []
        if (
            current_pattern
            not in ("semver", "semver-prerelease", "semver-variant", "numeric-variant")
            and repo_tags
        ):
            # Filter to numeric release tags (semver-like): 3, 3.14, 3.14.3 etc.
            numeric_tags = []
            for t in repo_tags:
                p = _classify_tag(t)
                if p in ("semver", "numeric"):
                    numeric_tags.append(t)

            if numeric_tags:
                # Sort to find the most specific one (3 < 3.14 < 3.14.3)
                numeric_tags.sort(
                    key=lambda x: [
                        int(c)
                        for c in x.lstrip("v").split(".")
                        if x.lstrip("v").replace(".", "").isdigit()
                    ]
                )

                most_specific = numeric_tags[-1]
                # Identify hierarchy: if most specific is 3.14.3, we want [3, 3.14, 3.14.3]
                # but only if those tags actually exist in numeric_tags.
                parts = most_specific.lstrip("v").split(".")
                hierarchy = []
                for i in range(1, len(parts) + 1):
                    prefix = ".".join(parts[:i])
                    if f"v{prefix}" in numeric_tags:
                        hierarchy.append(f"v{prefix}")
                    elif prefix in numeric_tags:
                        hierarchy.append(prefix)

                release_lines = hierarchy

            # Fallback if no numeric hierarchy found.
            if not release_lines:
                semver_tags = [
                    t
                    for t in repo_tags
                    if _classify_tag(t) in ("semver", "calver", "semver-variant")
                ]
                if semver_tags:
                    semver_tags.sort(key=len, reverse=True)
                    release_lines = [semver_tags[0]]

        report = {
            "analyzer": self.name,
            "repository": repository,
            "total_tags": len(tags),
            "dominant_pattern": dominant,
            "semver_compliant_percentage": semver_compliant,
            "patterns": patterns,
            "variants": [
                {
                    "name": v,
                    "count": count,
                    "percentage": round(count / len(tags) * 100, 1) if tags else 0,
                    "examples": sorted(variant_examples[v])[:10],
                }
                for v, count in sorted(
                    variant_counts.items(), key=lambda x: x[1], reverse=True
                )
            ],
            "aliases": aliases,
            "release_lines": release_lines,
            **upstream.fields(),
        }

        return report
