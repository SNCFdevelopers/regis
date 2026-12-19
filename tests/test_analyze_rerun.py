"""Tests for the --rerun and --report flags of the analyze command."""

import json
from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner

from regis.core.model.report import REPORT_SCHEMA_VERSION
from regis.adapters.driving.cli.cli import main
from regis.core.domain.analyzers.metadata import MetadataAnalyzer


class TestRerunReportFlagValidation:
    """Mutual dependency validation between --rerun and --report."""

    def test_rerun_requires_report(self):
        runner = CliRunner()
        result = runner.invoke(main, ["analyze", "--rerun", "metadata"])
        assert result.exit_code != 0
        assert "requires --report" in result.output

    def test_report_requires_rerun(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            Path("report_dir").mkdir()
            result = runner.invoke(main, ["analyze", "--report", "report_dir"])
        assert result.exit_code != 0
        assert "requires --rerun" in result.output

    def test_no_url_without_rerun(self):
        runner = CliRunner()
        result = runner.invoke(main, ["analyze"])
        assert result.exit_code != 0


class TestRerunUnknownAnalyzer:
    """Error handling for unrecognised analyzer names."""

    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    def test_rerun_unknown_analyzer(self, mock_discover):
        mock_discover.return_value = {"metadata": MetadataAnalyzer}

        runner = CliRunner()
        with runner.isolated_filesystem():
            Path("report_dir").mkdir()
            result = runner.invoke(
                main,
                ["analyze", "--rerun", "nonexistent", "--report", "report_dir"],
            )

        assert result.exit_code != 0
        assert "Unknown analyzer" in result.output


class TestRerunReportNotFound:
    """Error when the report directory exists but contains no report.json."""

    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    def test_rerun_report_not_found(self, mock_discover):
        mock_discover.return_value = {"metadata": MetadataAnalyzer}

        runner = CliRunner()
        with runner.isolated_filesystem():
            empty_dir = Path("empty_report")
            empty_dir.mkdir()
            result = runner.invoke(
                main,
                ["analyze", "--rerun", "metadata", "--report", str(empty_dir)],
            )

        assert result.exit_code != 0
        assert "Report not found" in result.output


class TestRerunMetadataUpdatesReport:
    """Happy-path: metadata analyzer patches an existing report on disk."""

    @patch("regis.core.application.evaluate.validate_report")
    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    def test_rerun_metadata_updates_report(self, mock_discover, mock_validate):
        mock_discover.return_value = {"metadata": MetadataAnalyzer}

        existing_report = {
            "version": "0.1.0",
            "request": {
                "url": "registry.example/repo:latest",
                "analyzers": [],
                "registry": "r",
                "repository": "repo",
                "tag": "latest",
                "timestamp": "2024-01-01T00:00:00+00:00",
            },
            "results": {},
        }

        runner = CliRunner()
        with runner.isolated_filesystem():
            report_dir = Path("my_report")
            report_dir.mkdir()
            (report_dir / "report.json").write_text(
                json.dumps(existing_report), encoding="utf-8"
            )

            result = runner.invoke(
                main,
                [
                    "analyze",
                    "--rerun",
                    "metadata",
                    "--report",
                    str(report_dir),
                    "-m",
                    "PROJECT_ID=PROJ-42",
                ],
            )

            assert result.exit_code == 0, result.output

            updated = json.loads(
                (report_dir / "report.json").read_text(encoding="utf-8")
            )
            assert "metadata" in updated["results"]
            assert updated["metadata"]["PROJECT_ID"] == "PROJ-42"
            # A report written before producers existed gets no partial object.
            assert "producers" not in updated

    @patch("regis.core.application.evaluate.validate_report")
    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    def test_rerun_refreshes_only_its_producer(self, mock_discover, mock_validate):
        mock_discover.return_value = {"metadata": MetadataAnalyzer}
        oci = {"depends_on": "time"}
        existing_report = {
            "version": "0.1.0",
            "request": {
                "url": "registry.example/repo:latest",
                "analyzers": [],
                "registry": "r",
                "repository": "repo",
                "tag": "latest",
                "timestamp": "2024-01-01T00:00:00+00:00",
            },
            "results": {"oci": {"analyzer": "oci"}},
            "producers": {"oci": oci, "metadata": {"depends_on": "time"}},
        }

        runner = CliRunner()
        with runner.isolated_filesystem():
            report_dir = Path("my_report")
            report_dir.mkdir()
            (report_dir / "report.json").write_text(
                json.dumps(existing_report), encoding="utf-8"
            )

            result = runner.invoke(
                main,
                ["analyze", "--rerun", "metadata", "--report", str(report_dir)],
            )

            assert result.exit_code == 0, result.output
            updated = json.loads(
                (report_dir / "report.json").read_text(encoding="utf-8")
            )
            assert updated["producers"] == {
                "oci": oci,
                "metadata": {"depends_on": "call"},
            }

    @patch("regis.core.application.evaluate.validate_report")
    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    def test_rerun_metadata_result_contains_analyzer_key(
        self, mock_discover, mock_validate
    ):
        """The metadata result dict written to results["metadata"] should carry the
        "analyzer" key set to "metadata"."""
        mock_discover.return_value = {"metadata": MetadataAnalyzer}

        existing_report = {
            "version": "0.1.0",
            "request": {
                "url": "registry.example/repo:latest",
                "analyzers": [],
                "registry": "r",
                "repository": "repo",
                "tag": "latest",
                "timestamp": "2024-01-01T00:00:00+00:00",
            },
            "results": {},
        }

        runner = CliRunner()
        with runner.isolated_filesystem():
            report_dir = Path("my_report")
            report_dir.mkdir()
            (report_dir / "report.json").write_text(
                json.dumps(existing_report), encoding="utf-8"
            )

            result = runner.invoke(
                main,
                [
                    "analyze",
                    "--rerun",
                    "metadata",
                    "--report",
                    str(report_dir),
                ],
            )

            assert result.exit_code == 0, result.output

            updated = json.loads(
                (report_dir / "report.json").read_text(encoding="utf-8")
            )
            assert updated["results"]["metadata"]["analyzer"] == "metadata"


class TestRerunReplaysPlaybookEvaluation:
    """Playbook re-evaluation must run during --rerun."""

    @patch("regis.core.application.evaluate.validate_report")
    @patch("regis.core.application.evaluate.run_playbooks")
    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    def test_rerun_replays_playbook_evaluation(
        self, mock_discover, mock_run_playbooks, mock_validate
    ):
        mock_discover.return_value = {"metadata": MetadataAnalyzer}

        existing_report = {
            "version": "0.1.0",
            "request": {
                "url": "registry.example/repo:latest",
                "analyzers": [],
                "registry": "r",
                "repository": "repo",
                "tag": "latest",
                "timestamp": "2024-01-01T00:00:00+00:00",
            },
            "results": {},
        }

        # run_playbooks must return a valid report-shaped dict so that
        # validate_report and subsequent writes don't blow up.
        mock_run_playbooks.return_value = {
            **existing_report,
            "results": {"metadata": {"analyzer": "metadata", "valid": True}},
        }

        runner = CliRunner()
        with runner.isolated_filesystem():
            report_dir = Path("my_report")
            report_dir.mkdir()
            (report_dir / "report.json").write_text(
                json.dumps(existing_report), encoding="utf-8"
            )

            result = runner.invoke(
                main,
                [
                    "analyze",
                    "--rerun",
                    "metadata",
                    "--report",
                    str(report_dir),
                ],
            )

            assert result.exit_code == 0, result.output
            mock_run_playbooks.assert_called_once()


class TestRerunMergeMeta:
    """--merge-meta merges new keys into existing metadata instead of replacing."""

    def _write_report(self, report_dir: Path, metadata: dict) -> None:
        report = {
            "version": "0.1.0",
            "request": {
                "url": "registry.example/repo:latest",
                "analyzers": [],
                "registry": "r",
                "repository": "repo",
                "tag": "latest",
                "timestamp": "2024-01-01T00:00:00+00:00",
            },
            "metadata": metadata,
            "results": {},
        }
        (report_dir / "report.json").write_text(json.dumps(report), encoding="utf-8")

    @patch("regis.core.application.evaluate.validate_report")
    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    def test_merge_meta_preserves_existing_keys(self, mock_discover, mock_validate):
        mock_discover.return_value = {"metadata": MetadataAnalyzer}

        runner = CliRunner()
        with runner.isolated_filesystem():
            report_dir = Path("my_report")
            report_dir.mkdir()
            self._write_report(
                report_dir, {"EXISTING_KEY": "kept", "SHARED_KEY": "old"}
            )

            result = runner.invoke(
                main,
                [
                    "analyze",
                    "--rerun",
                    "metadata",
                    "--report",
                    str(report_dir),
                    "--merge-meta",
                    "-m",
                    "SHARED_KEY=new",
                    "-m",
                    "NEW_KEY=added",
                ],
            )

            assert result.exit_code == 0, result.output
            updated = json.loads(
                (report_dir / "report.json").read_text(encoding="utf-8")
            )
            assert updated["metadata"]["EXISTING_KEY"] == "kept"
            assert updated["metadata"]["SHARED_KEY"] == "new"
            assert updated["metadata"]["NEW_KEY"] == "added"

    @patch("regis.core.application.evaluate.validate_report")
    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    def test_without_merge_meta_replaces_metadata(self, mock_discover, mock_validate):
        mock_discover.return_value = {"metadata": MetadataAnalyzer}

        runner = CliRunner()
        with runner.isolated_filesystem():
            report_dir = Path("my_report")
            report_dir.mkdir()
            self._write_report(report_dir, {"EXISTING_KEY": "lost"})

            result = runner.invoke(
                main,
                [
                    "analyze",
                    "--rerun",
                    "metadata",
                    "--report",
                    str(report_dir),
                    "-m",
                    "NEW_KEY=only",
                ],
            )

            assert result.exit_code == 0, result.output
            updated = json.loads(
                (report_dir / "report.json").read_text(encoding="utf-8")
            )
            assert "EXISTING_KEY" not in updated["metadata"]
            assert updated["metadata"]["NEW_KEY"] == "only"


class TestRerunBackfillsSchemaVersion:
    """A legacy report (no schemaVersion) flows through --rerun under real validation."""

    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    def test_rerun_backfills_schema_version(self, mock_discover):
        mock_discover.return_value = {"metadata": MetadataAnalyzer}

        legacy_report = {
            "version": "0.1.0",
            "request": {
                "url": "r/repo:latest",
                "registry": "r",
                "repository": "repo",
                "tag": "latest",
                "analyzers": ["metadata"],
                "timestamp": "2024-01-01T00:00:00+00:00",
            },
            "results": {},
        }

        runner = CliRunner()
        with runner.isolated_filesystem():
            report_dir = Path("my_report")
            report_dir.mkdir()
            (report_dir / "report.json").write_text(
                json.dumps(legacy_report), encoding="utf-8"
            )

            result = runner.invoke(
                main,
                [
                    "analyze",
                    "--rerun",
                    "metadata",
                    "--report",
                    str(report_dir),
                    "-m",
                    "PROJECT_ID=PROJ-42",
                ],
            )

            assert result.exit_code == 0, result.output
            updated = json.loads(
                (report_dir / "report.json").read_text(encoding="utf-8")
            )
            assert updated["schemaVersion"] == REPORT_SCHEMA_VERSION
