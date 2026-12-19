"""Tests for 'regis rules show' and 'rules evaluate' commands."""

import json
from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner

from regis.adapters.driving.cli.cli import main

# Minimal analysis report that satisfies the report schema
_MINIMAL_REPORT = {
    "schemaVersion": 1,
    "version": "0.1.0",
    "request": {
        "url": "docker.io/library/nginx:latest",
        "registry": "docker.io",
        "repository": "library/nginx",
        "tag": "latest",
        "analyzers": [],
        "timestamp": "2026-12-19T00:00:00+00:00",
    },
    "results": {},
}

_PLAYBOOK_HEAD = (
    "apiVersion: regis.io/v1alpha1\n"
    "kind: Playbook\n"
    "metadata:\n"
    "  name: rules-under-test\n"
    "  labels:\n"
    '    app.kubernetes.io/version: "1.0.0"\n'
)


def _playbook(tmp_path: Path, rules: str = "  rules: []\n") -> Path:
    """A v1alpha1 playbook whose ``spec`` holds *rules* (YAML, indented two spaces)."""
    p = tmp_path / "playbook.yaml"
    p.write_text(_PLAYBOOK_HEAD + "spec:\n" + rules, encoding="utf-8")
    return p


class TestRulesShow:
    def test_show_existing_rule(self):
        runner = CliRunner()
        result = runner.invoke(main, ["rules", "show", "registry-domain-whitelist"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["slug"] == "registry-domain-whitelist"
        assert data["level"] == "critical"

    def test_show_unknown_rule_fails(self):
        runner = CliRunner()
        result = runner.invoke(main, ["rules", "show", "nonexistent-slug"])
        assert result.exit_code != 0
        assert "not found" in result.output.lower()

    def test_show_with_nonexistent_rules_file_fails(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(
            main,
            [
                "rules",
                "show",
                "registry-domain-whitelist",
                "--rules",
                str(tmp_path / "missing.yaml"),
            ],
        )
        # A playbook that cannot be read is an error, not an empty one
        assert result.exit_code != 0
        assert "Failed to load playbook" in result.output

    def test_show_yaml_format(self):
        import yaml

        runner = CliRunner()
        result = runner.invoke(
            main,
            ["rules", "show", "registry-domain-whitelist", "--format", "yaml"],
        )
        assert result.exit_code == 0
        data = yaml.safe_load(result.output)
        assert data["slug"] == "registry-domain-whitelist"
        assert data["level"] == "critical"
        # YAML formatting hints: no JSON braces around the top-level
        assert not result.output.lstrip().startswith("{")

    def test_show_yaml_format_short_flag(self):
        import yaml

        runner = CliRunner()
        result = runner.invoke(
            main,
            ["rules", "show", "registry-domain-whitelist", "-f", "yaml"],
        )
        assert result.exit_code == 0
        data = yaml.safe_load(result.output)
        assert data["slug"] == "registry-domain-whitelist"

    def test_show_invalid_format_rejected(self):
        runner = CliRunner()
        result = runner.invoke(
            main,
            ["rules", "show", "registry-domain-whitelist", "--format", "toml"],
        )
        assert result.exit_code != 0


class TestRulesList:
    def test_markdown_with_params_shows_options(self):
        """rules list --format markdown renders params for rules that have them."""
        runner = CliRunner()
        result = runner.invoke(main, ["rules", "list", "--format", "markdown"])
        assert result.exit_code == 0
        # registry-domain-whitelist has params.domains
        assert "domains" in result.output

    def test_nonexistent_rules_file_fails(self, tmp_path):
        """A --rules file that does not exist is an error, not the catalogue."""
        runner = CliRunner()
        result = runner.invoke(
            main,
            ["rules", "list", "--rules", str(tmp_path / "ghost.yaml")],
        )
        assert result.exit_code != 0
        assert "Failed to load playbook" in result.output

    def test_lists_the_rules_of_a_v1alpha1_playbook(self, tmp_path):
        """The rules under ``spec`` are read: a bare ``rules:`` key was, silently not."""
        playbook = _playbook(
            tmp_path,
            "  rules:\n"
            "    - provider: core\n"
            "      criterion: registry-domain-whitelist\n"
            "      slug: only-this-one\n",
        )
        runner = CliRunner()
        result = runner.invoke(main, ["rules", "list", "--rules", str(playbook)])
        assert result.exit_code == 0, result.output
        assert "only-this-one" in result.output
        assert "cve-count" not in result.output


class TestRulesEvaluate:
    def _write_report(self, tmp_path: Path, report: dict | None = None) -> Path:
        p = tmp_path / "report.json"
        p.write_text(json.dumps(report or _MINIMAL_REPORT), encoding="utf-8")
        return p

    def test_stdout_output(self, tmp_path):
        report_file = self._write_report(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["rules", "evaluate", str(report_file)])
        assert result.exit_code == 0
        assert "Rules Evaluation Score" in result.output

    def test_file_output(self, tmp_path):
        report_file = self._write_report(tmp_path)
        out_file = tmp_path / "eval.json"
        runner = CliRunner()
        result = runner.invoke(
            main,
            ["rules", "evaluate", str(report_file), "-o", str(out_file)],
        )
        assert result.exit_code == 0
        assert out_file.exists()
        data = json.loads(out_file.read_text(encoding="utf-8"))
        assert "score" in data
        assert "rules" in data

    def test_with_rules_yaml(self, tmp_path):
        report_file = self._write_report(tmp_path)
        rules_yaml = _playbook(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main,
            ["rules", "evaluate", str(report_file), "--rules", str(rules_yaml)],
        )
        assert result.exit_code == 0

    def test_invalid_report_json_fails(self, tmp_path):
        bad = tmp_path / "bad.json"
        bad.write_text("not json", encoding="utf-8")
        runner = CliRunner()
        result = runner.invoke(main, ["rules", "evaluate", str(bad)])
        assert result.exit_code != 0
        assert "Failed to load report file" in result.output

    def test_invalid_rules_yaml_fails(self, tmp_path):
        report_file = self._write_report(tmp_path)
        bad_rules = tmp_path / "bad.yaml"
        bad_rules.write_text(":\ninvalid:\n  - yaml: [unclosed", encoding="utf-8")
        runner = CliRunner()
        result = runner.invoke(
            main,
            ["rules", "evaluate", str(report_file), "--rules", str(bad_rules)],
        )
        assert result.exit_code != 0
        assert "Failed to load playbook" in result.output

    def test_report_off_the_schema_fails(self, tmp_path):
        report_file = self._write_report(tmp_path, {"results": {}})
        runner = CliRunner()
        result = runner.invoke(main, ["rules", "evaluate", str(report_file)])
        assert result.exit_code != 0
        assert "Report schema validation failed" in result.output

    def test_rules_off_the_playbook_schema_fail(self, tmp_path):
        report_file = self._write_report(tmp_path)
        rules_yaml = _playbook(tmp_path, "  rules: nope\n")
        runner = CliRunner()
        result = runner.invoke(
            main,
            ["rules", "evaluate", str(report_file), "--rules", str(rules_yaml)],
        )
        assert result.exit_code != 0
        assert "spec.rules" in result.output

    def test_fail_flag_exits_nonzero_on_breach(self, tmp_path):
        """--fail exits 1 when a failing rule meets the fail-level threshold.

        registry-domain-whitelist is no longer auto-injected; a rules file that
        declares it explicitly must be provided so the evaluator runs it.
        """
        report_file = self._write_report(
            tmp_path,
            {
                **_MINIMAL_REPORT,
                "request": {
                    **_MINIMAL_REPORT["request"],
                    "registry": "unknown.registry.io",
                },
            },
        )
        rules_yaml = _playbook(
            tmp_path,
            "  rules:\n"
            "    - provider: core\n"
            "      criterion: registry-domain-whitelist\n"
            "      slug: registry-domain-whitelist\n",
        )
        runner = CliRunner()
        result = runner.invoke(
            main,
            [
                "rules",
                "evaluate",
                str(report_file),
                "--rules",
                str(rules_yaml),
                "--fail",
                "--fail-level",
                "critical",
            ],
        )
        assert result.exit_code != 0

    def test_fail_flag_exits_zero_no_breach(self, tmp_path):
        """--fail exits 0 when the failing rule is below the fail-level threshold."""
        # Use docker.io which passes the whitelist check
        report_file = self._write_report(tmp_path)
        runner = CliRunner()
        with patch("regis.core.domain.rules.evaluator.evaluate_rules") as mock_eval:
            mock_eval.return_value = {
                "score": 100,
                "all_rules": ["r1"],
                "passed_rules": ["r1"],
                "by_tag": {},
                "rules": [
                    {
                        "slug": "r1",
                        "passed": True,
                        "level": "info",
                        "status": "passed",
                        "message": "",
                    }
                ],
            }
            result = runner.invoke(
                main,
                [
                    "rules",
                    "evaluate",
                    str(report_file),
                    "--fail",
                    "--fail-level",
                    "critical",
                ],
            )
        assert result.exit_code == 0
