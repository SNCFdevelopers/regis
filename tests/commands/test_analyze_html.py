"""Integration tests for --html flag in regis analyze and evaluate."""

import json
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from regis.adapters.driving.cli.commands.analyze import analyze, evaluate_cmd
from regis.core.domain.analyzers.base import BaseAnalyzer

_MINIMAL_REPORT = {
    "request": {
        "registry": "registry-1.docker.io",
        "repository": "library/nginx",
        "tag": "latest",
        "digest": "sha256-abc",
        "timestamp": "2026-04-25T10:00:00+00:00",
        "analyzers": [],
    },
    "results": {
        "trivy": {"score": 80, "vulnerabilities": []},
    },
    "playbooks": [],
}


class _DummyAnalyzer(BaseAnalyzer):
    """Minimal stub analyzer for tests."""

    name = "dummy"

    def analyze(self, client, repo, tag, platform=None):
        return {"analyzer": "dummy"}

    def validate(self, report):
        pass

    def default_rules(self):
        return []


@pytest.fixture()
def runner():
    return CliRunner()


@pytest.fixture()
def _mock_analyze_infra(tmp_path):
    """Patch all infrastructure needed to run analyze without real analyzers.

    After the hexagonal refactor the normal-flow post-loop is owned by
    ``AnalyzeImage.run_and_evaluate``.  We mock ``build_analyze_image`` so
    the returned use-case captures what ``formats`` and ``sections`` were
    passed.  The fixture yields a dict with the key ``"build"`` (the
    ``build_analyze_image`` mock) and ``"use_case"`` (its return value).
    """
    dummy_client = MagicMock()
    dummy_client.get_digest.return_value = "sha256:abc"

    from regis.core.application.analyze_image import AnalysisResult

    mock_use_case = MagicMock()
    mock_use_case.run_and_evaluate.return_value = AnalysisResult(
        report=_MINIMAL_REPORT,
        has_breaches=False,
        breach_count=0,
        breached_slugs=[],
    )

    with (
        patch(
            "regis.adapters.driving.cli.commands.analyze.RegistryClient",
            return_value=dummy_client,
        ),
        patch(
            "regis.adapters.driving.cli.commands.analyze._discover_analyzers",
            return_value={"dummy": _DummyAnalyzer},
        ),
        patch(
            "regis.adapters.driving.cli.commands.analyze.build_analyze_image",
            return_value=mock_use_case,
        ) as mock_build,
    ):
        yield {"build": mock_build, "use_case": mock_use_case}


def test_html_flag_adds_html_format(runner, tmp_path, _mock_analyze_infra):
    """--html passes 'html' in the formats argument to run_and_evaluate."""
    result = runner.invoke(
        analyze,
        ["nginx:latest", "--html", "--output-dir", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    _, call_kwargs = _mock_analyze_infra["use_case"].run_and_evaluate.call_args
    assert "html" in call_kwargs["formats"]


def test_sections_forwarded_to_render(runner, tmp_path, _mock_analyze_infra):
    """--sections value is forwarded to build_analyze_image as sections kwarg."""
    result = runner.invoke(
        analyze,
        [
            "nginx:latest",
            "--html",
            "--sections",
            "summary",
            "--output-dir",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    # sections is wired into the FileReportSink constructor via build_analyze_image
    _, build_kwargs = _mock_analyze_infra["build"].call_args
    assert build_kwargs.get("sections") == "summary"


def test_evaluate_cmd_html_flag(runner, tmp_path):
    """evaluate --html passes 'html' in the formats handed to the use-case."""
    report_file = tmp_path / "report.json"
    report_file.write_text(json.dumps(_MINIMAL_REPORT), encoding="utf-8")

    with patch(
        "regis.adapters.driving.cli.commands.analyze.build_evaluate"
    ) as mock_build:
        result = runner.invoke(
            evaluate_cmd,
            [str(report_file), "--html", "--output-dir", str(tmp_path)],
        )
        assert result.exit_code == 0, result.output
        run_kwargs = mock_build.return_value.run.call_args.kwargs
        assert "html" in run_kwargs["formats"]


def test_evaluate_sections_forwarded_to_render(runner, tmp_path):
    """evaluate --sections value is forwarded to build_evaluate as sections kwarg."""
    report_file = tmp_path / "report.json"
    report_file.write_text(json.dumps(_MINIMAL_REPORT), encoding="utf-8")

    with patch(
        "regis.adapters.driving.cli.commands.analyze.build_evaluate"
    ) as mock_build:
        result = runner.invoke(
            evaluate_cmd,
            [
                str(report_file),
                "--html",
                "--sections",
                "trivy",
                "--output-dir",
                str(tmp_path),
            ],
        )
        assert result.exit_code == 0, result.output
        _, build_kwargs = mock_build.call_args
        assert build_kwargs.get("sections") == "trivy"


def test_render_and_save_html_writes_file(tmp_path):
    """render_and_save_reports with fmt=html writes report.html to disk."""
    from regis.adapters.driven.report.file_report_sink import render_and_save_reports

    with patch(
        "regis.adapters.driven.report.html.render_html_single",
        return_value="<html>ok</html>",
    ):
        # Plain strings without {format} placeholders: format_output_path returns them as-is.
        render_and_save_reports(
            _MINIMAL_REPORT,
            formats=["html"],
            output_template="report.html",
            output_dir_template=str(tmp_path),
            theme="default",
            pretty=True,
            sections="summary",
        )

    out = tmp_path / "report.html"
    assert out.exists()
    assert "<html>ok</html>" in out.read_text()


def test_html_not_in_formats_without_flag(runner, tmp_path, _mock_analyze_infra):
    """Without --html flag, 'html' is NOT in formats passed to run_and_evaluate."""
    result = runner.invoke(
        analyze,
        ["nginx:latest", "--output-dir", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    _, call_kwargs = _mock_analyze_infra["use_case"].run_and_evaluate.call_args
    assert "html" not in call_kwargs["formats"]
