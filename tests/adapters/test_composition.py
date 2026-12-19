"""Tests for the CLI composition root."""

from __future__ import annotations

import pytest

from regis.adapters.driven.registry.caching_image_inspector import (
    CachingImageInspector,
)
from regis.adapters.driven.registry.regctl_image_inspector import RegctlImageInspector
from regis.adapters.driven.report.file_report_sink import FileReportSink
from regis.adapters.driven.tools.subprocess_tool_runner import SubprocessToolRunner
from regis.adapters.driving.cli.composition import build_analyze_image
from regis.core.application.analyze_image import AnalyzeImage
from regis.core.model.image_reference import ImageReference

IMAGE = ImageReference(registry="reg.example", repository="ns/app", tag="1.0")


def test_build_returns_wired_analyze_image():
    uc = build_analyze_image("user", "pass")
    assert isinstance(uc, AnalyzeImage)
    assert isinstance(uc._tools, SubprocessToolRunner)


def test_build_forwards_the_tool_timeout():
    uc = build_analyze_image("user", "pass", tool_timeout=900)
    assert uc._tools._timeout == 900


def test_inspector_factory_builds_caching_regctl_inspector_for_image():
    uc = build_analyze_image("user", "pass")
    inspector = uc._inspector_factory(IMAGE)
    # The factory wraps the regctl inspector in the per-run cache.
    assert isinstance(inspector, CachingImageInspector)
    assert isinstance(inspector._delegate, RegctlImageInspector)


@pytest.fixture
def no_ambient_credentials(monkeypatch, tmp_path):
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
def test_upstream_inspector_never_gets_the_analyzed_registry_credentials():
    uc = build_analyze_image("user", "pass")
    upstream = ImageReference(
        registry="docker.io", repository="library/redis", tag="latest"
    )
    inspector = uc._upstream_inspector_factory(upstream)
    assert isinstance(inspector, CachingImageInspector)
    client = inspector._delegate._client
    assert (client.registry, client.repository) == ("docker.io", "library/redis")
    assert client.username is None
    assert client.password is None


@pytest.mark.usefixtures("no_ambient_credentials")
def test_upstream_inspector_gets_the_credentials_of_its_own_registry():
    uc = build_analyze_image(
        "user", "pass", auths=["harbor.example=user:pass", "docker.io=hub:token"]
    )
    upstream = ImageReference(
        registry="docker.io", repository="library/redis", tag="latest"
    )
    client = uc._upstream_inspector_factory(upstream)._delegate._client
    assert (client.username, client.password) == ("hub", "token")


def test_build_wires_file_report_sink_with_default_template():
    """Default call wires a FileReportSink with the default output_dir_template."""
    uc = build_analyze_image("user", "pass")
    assert isinstance(uc._sink, FileReportSink)


def test_build_captures_custom_output_dir_template():
    """Custom output_dir_template is forwarded to the FileReportSink."""
    uc = build_analyze_image("user", "pass", output_dir_template="reports/custom")
    assert isinstance(uc._sink, FileReportSink)
    assert uc._sink._output_dir_template == "reports/custom"


def test_build_evaluate_returns_wired_evaluate():
    from regis.adapters.driving.cli.composition import build_evaluate
    from regis.core.application.evaluate import Evaluate

    ev = build_evaluate()
    assert isinstance(ev, Evaluate)
    assert isinstance(ev._sink, FileReportSink)


def test_build_evaluate_captures_custom_output_dir_template():
    from regis.adapters.driving.cli.composition import build_evaluate

    ev = build_evaluate(output_dir_template="reports/dry-run/custom")
    assert ev._sink._output_dir_template == "reports/dry-run/custom"


def test_build_analyze_image_wires_presentation_renderer():
    from regis.adapters.driven.report.presentation_renderer import (
        CookiecutterPresentationRenderer,
    )

    uc = build_analyze_image("user", "pass", output_dir_template="reports/custom")
    assert isinstance(uc._presentation, CookiecutterPresentationRenderer)
    assert uc._presentation._output_dir_template == "reports/custom"


def test_build_evaluate_wires_presentation_renderer():
    from regis.adapters.driven.report.presentation_renderer import (
        CookiecutterPresentationRenderer,
    )
    from regis.adapters.driving.cli.composition import build_evaluate

    ev = build_evaluate(output_dir_template="reports/dry-run/custom")
    assert isinstance(ev._presentation, CookiecutterPresentationRenderer)
    assert ev._presentation._output_dir_template == "reports/dry-run/custom"


def test_build_analyze_image_wires_caching_tool_runner():
    from regis.adapters.driven.tools.caching_tool_runner import CachingToolRunner
    from regis.adapters.driven.tools.subprocess_tool_runner import SubprocessToolRunner
    from regis.adapters.driving.cli.composition import build_analyze_image

    uc = build_analyze_image("alice", "s3cret")
    assert uc._tools_decorator is not None
    decorated = uc._tools_decorator(SubprocessToolRunner("alice", "s3cret"), True)
    assert isinstance(decorated, CachingToolRunner)
