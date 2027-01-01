"""Integration tests for --html flag in regis analyze and evaluate."""

import json
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from regis.adapters.driving.cli.commands.analyze import analyze, evaluate_cmd
from regis.core.application.judge_report import JudgedReport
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
def _mock_analyze_infra():
    """Run analyze without real analyzers; yield the mocked JudgeReport builder."""
    client = MagicMock()
    client.get_digest.return_value = "sha256:abc"
    target = "regis.adapters.driving.cli.commands.analyze"
    with (
        patch(f"{target}.RegistryClient", return_value=client),
        patch(f"{target}._discover_analyzers", return_value={"dummy": _DummyAnalyzer}),
        patch(f"{target}.build_analyze_image") as build_analysis,
        patch(f"{target}.build_judge_report") as build,
    ):
        build_analysis.return_value.analyze.return_value = _MINIMAL_REPORT
        build.return_value.run.return_value = JudgedReport(_MINIMAL_REPORT)
        yield build


def test_html_flag_adds_html_format(runner, tmp_path, _mock_analyze_infra):
    """--html passes 'html' in the formats the report is emitted in."""
    result = runner.invoke(
        analyze,
        ["nginx:latest", "--html", "--output-dir", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    assert "html" in _mock_analyze_infra.return_value.run.call_args.kwargs["formats"]


def test_sections_forwarded_to_render(runner, tmp_path, _mock_analyze_infra):
    """--sections value is forwarded to build_judge_report as sections kwarg."""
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
    assert _mock_analyze_infra.call_args.kwargs["sections"] == "summary"


def test_evaluate_cmd_html_flag(runner, tmp_path):
    """evaluate --html passes 'html' in the formats handed to the use-case."""
    report_file = tmp_path / "report.json"
    report_file.write_text(json.dumps(_MINIMAL_REPORT), encoding="utf-8")

    with patch(
        "regis.adapters.driving.cli.commands.analyze.build_judge_report"
    ) as mock_build:
        result = runner.invoke(
            evaluate_cmd,
            [str(report_file), "--html", "--output-dir", str(tmp_path)],
        )
        assert result.exit_code == 0, result.output
        run_kwargs = mock_build.return_value.run.call_args.kwargs
        assert "html" in run_kwargs["formats"]


def test_evaluate_sections_forwarded_to_render(runner, tmp_path):
    """evaluate --sections value is forwarded to build_judge_report as sections kwarg."""
    report_file = tmp_path / "report.json"
    report_file.write_text(json.dumps(_MINIMAL_REPORT), encoding="utf-8")

    with patch(
        "regis.adapters.driving.cli.commands.analyze.build_judge_report"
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
    """Without --html flag, 'html' is NOT in the formats."""
    result = runner.invoke(
        analyze,
        ["nginx:latest", "--output-dir", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    kwargs = _mock_analyze_infra.return_value.run.call_args.kwargs
    assert "html" not in kwargs["formats"]
