"""Reading the upstream through a pull-through cache (REGIS_UPSTREAM_MIRRORS)."""

from __future__ import annotations

import click
import pytest

from regis.adapters.driven.registry.mirrors import (
    UPSTREAM_MIRRORS,
    mirrors_from_env,
    parse_mirrors,
    through_mirror,
)
from regis.adapters.driving.cli.composition import build_analyze_image
from regis.core.model.image_reference import ImageReference

REDIS = ImageReference(registry="docker.io", repository="library/redis", tag="latest")


def test_parse_mirrors() -> None:
    assert parse_mirrors(
        " Docker.io = harbor.example/dockerhub/ , ghcr.io=cache.example:5000,, "
    ) == {
        "docker.io": ("harbor.example", "dockerhub"),
        "ghcr.io": ("cache.example:5000", ""),
    }
    assert parse_mirrors("registry-1.docker.io=h/p") == {"docker.io": ("h", "p")}
    assert parse_mirrors("") == {}


@pytest.mark.parametrize("value", ["docker.io", "=h/p", "docker.io=", "docker.io=/"])
def test_a_malformed_pair_is_refused(value: str) -> None:
    with pytest.raises(ValueError, match=UPSTREAM_MIRRORS):
        parse_mirrors(value)


def test_through_mirror() -> None:
    mirrors = {"docker.io": ("harbor.example", "dockerhub"), "ghcr.io": ("c", "")}
    assert through_mirror(REDIS, mirrors) == ImageReference(
        registry="harbor.example", repository="dockerhub/library/redis", tag="latest"
    )
    ghcr = ImageReference(registry="ghcr.io", repository="o/r", tag="1")
    assert through_mirror(ghcr, mirrors).registry == "c"
    assert through_mirror(ghcr, mirrors).repository == "o/r"
    quay = ImageReference(registry="quay.io", repository="o/r", tag="1")
    assert through_mirror(quay, mirrors) is quay


def test_mirrors_from_env() -> None:
    assert mirrors_from_env({UPSTREAM_MIRRORS: "docker.io=h/p"}) == {
        "docker.io": ("h", "p")
    }
    assert mirrors_from_env({}) == {}


@pytest.fixture
def no_ambient_credentials(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    """Hide the workstation's Docker config and registry variables."""
    monkeypatch.setenv("HOME", str(tmp_path))
    for var in (
        "DOCKER_AUTH_CONFIG",
        "DOCKER_HUB_USERNAME",
        "DOCKER_HUB_PASSWORD",
        "DOCKER_USERNAME",
        "DOCKER_PASSWORD",
        "REGIS_USERNAME",
        "REGIS_PASSWORD",
    ):
        monkeypatch.delenv(var, raising=False)


@pytest.mark.usefixtures("no_ambient_credentials")
def test_the_upstream_is_read_through_the_cache_with_its_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(UPSTREAM_MIRRORS, "docker.io=harbor.example/dockerhub")
    uc = build_analyze_image(
        "user", "pass", auths=["harbor.example=robot:secret", "docker.io=hub:token"]
    )
    client = uc._upstream_inspector_factory(REDIS)._delegate._client
    assert (client.registry, client.repository) == (
        "harbor.example",
        "dockerhub/library/redis",
    )
    assert (client.username, client.password) == ("robot", "secret")


def test_a_malformed_setting_stops_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(UPSTREAM_MIRRORS, "docker.io")
    with pytest.raises(click.ClickException, match=UPSTREAM_MIRRORS):
        build_analyze_image("user", "pass")
