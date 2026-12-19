"""Read the upstream through a pull-through cache (#991).

``freshness`` and ``versioning`` read the upstream registry: across a fleet,
anonymous Docker Hub pulls run out. ``REGIS_UPSTREAM_MIRRORS`` sends those reads
to a pull-through cache instead, such as a Harbor proxy-cache project:

    REGIS_UPSTREAM_MIRRORS=docker.io=harbor.example/dockerhub,ghcr.io=harbor.example/ghcr

``docker.io/library/redis`` is then read as ``harbor.example/dockerhub/library/redis``.
The report still names the upstream; only where it is read changes.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from regis.core.model.image_reference import ImageReference

UPSTREAM_MIRRORS = "REGIS_UPSTREAM_MIRRORS"

_DOCKER_HUB = frozenset({"docker.io", "index.docker.io", "registry-1.docker.io"})


def _registry_key(registry: str) -> str:
    registry = registry.strip().lower()
    return "docker.io" if registry in _DOCKER_HUB else registry


def parse_mirrors(value: str) -> dict[str, tuple[str, str]]:
    """Parse ``upstream=host[/prefix]`` pairs, comma separated.

    Returns ``{upstream registry: (mirror host, path prefix)}``. A malformed
    pair raises ValueError: a mistyped cache must not fall back on Docker Hub
    silently.
    """
    mirrors: dict[str, tuple[str, str]] = {}
    for raw in value.split(","):
        pair = raw.strip()
        if not pair:
            continue
        upstream, sep, target = pair.partition("=")
        target = target.strip().strip("/")
        if not sep or not upstream.strip() or not target:
            raise ValueError(
                f"{UPSTREAM_MIRRORS}: expected upstream=host[/prefix], got {pair!r}"
            )
        host, _, prefix = target.partition("/")
        mirrors[_registry_key(upstream)] = (host, prefix.strip("/"))
    return mirrors


def mirrors_from_env(
    env: Mapping[str, str] | None = None,
) -> dict[str, tuple[str, str]]:
    """Return the mirrors configured in ``REGIS_UPSTREAM_MIRRORS``; empty when unset."""
    return parse_mirrors(
        (env if env is not None else os.environ).get(UPSTREAM_MIRRORS, "")
    )


def through_mirror(
    image: ImageReference, mirrors: Mapping[str, tuple[str, str]]
) -> ImageReference:
    """Return where to read *image*: its mirror when one is configured, else itself."""
    mirror = mirrors.get(_registry_key(image.registry))
    if mirror is None:
        return image
    host, prefix = mirror
    repository = f"{prefix}/{image.repository}" if prefix else image.repository
    return ImageReference(
        registry=host, repository=repository, tag=image.tag, platform=image.platform
    )
