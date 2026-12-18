"""Tests for the grype subprocess wrapper."""

import subprocess
from unittest.mock import MagicMock, patch

import pytest

from regis.core.domain.errors import ToolError
from regis.adapters.driven.tools.grype import run_grype


def _missing(_name):
    raise ToolError("grype not found")


_SAMPLE = '{"descriptor": {"name": "grype", "version": "0.112.0"}, "matches": []}'


class TestRunGrype:
    def test_not_found(self):
        with patch("regis.adapters.driven.tools.grype.ensure_tool", _missing):
            with pytest.raises(ToolError, match="not found"):
                run_grype("alpine:3.20")

    @patch("regis.adapters.driven.tools.grype.ensure_tool")
    @patch("regis.adapters.driven.tools.grype.subprocess.run")
    def test_success_and_args(self, mock_run, mock_ensure):
        mock_ensure.return_value = "/usr/local/bin/grype"
        mock_run.return_value = MagicMock(stdout=_SAMPLE)

        result = run_grype("alpine:3.20")
        assert result["descriptor"]["version"] == "0.112.0"

        args = mock_run.call_args[0][0]
        assert args[0] == "/usr/local/bin/grype"
        assert args[1] == "alpine:3.20"
        assert "json" in args  # -o json

        kwargs = mock_run.call_args[1]
        assert kwargs["check"] is True
        assert kwargs["env"] is not None

    @patch("regis.adapters.driven.tools.grype.ensure_tool")
    @patch("regis.adapters.driven.tools.grype.subprocess.run")
    def test_creds_and_platform(self, mock_run, mock_ensure):
        mock_ensure.return_value = "/usr/local/bin/grype"
        mock_run.return_value = MagicMock(stdout=_SAMPLE)

        run_grype("alpine:3.20", username="u", password="p", platform="linux/arm64")

        args = mock_run.call_args[0][0]
        env = mock_run.call_args[1]["env"]
        assert "--platform" in args and "linux/arm64" in args
        # grype has no GRYPE_REGISTRY_AUTH_*; it honors the syft auth env vars.
        assert env["SYFT_REGISTRY_AUTH_USERNAME"] == "u"
        assert env["SYFT_REGISTRY_AUTH_PASSWORD"] == "p"

    @patch("regis.adapters.driven.tools.grype.ensure_tool")
    @patch("regis.adapters.driven.tools.grype.subprocess.run")
    def test_regis_env_not_forwarded_without_explicit_creds(
        self, mock_run, mock_ensure, monkeypatch
    ):
        """The global pair is scoped upstream (auth.py); the wrapper never reads it."""
        mock_ensure.return_value = "/usr/local/bin/grype"
        mock_run.return_value = MagicMock(stdout=_SAMPLE)
        monkeypatch.setenv("REGIS_USERNAME", "envuser")
        monkeypatch.setenv("REGIS_PASSWORD", "envpass")

        run_grype("alpine:3.20")

        env = mock_run.call_args[1]["env"]
        assert "SYFT_REGISTRY_AUTH_USERNAME" not in env
        assert "SYFT_REGISTRY_AUTH_PASSWORD" not in env

    @patch("regis.adapters.driven.tools.grype.ensure_tool")
    @patch("regis.adapters.driven.tools.grype.subprocess.run")
    def test_called_process_error(self, mock_run, mock_ensure):
        mock_ensure.return_value = "/usr/local/bin/grype"
        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["grype"], stderr="boom"
        )
        with pytest.raises(ToolError, match="grype failed: boom"):
            run_grype("alpine:3.20")

    @patch("regis.adapters.driven.tools.grype.ensure_tool")
    @patch("regis.adapters.driven.tools.grype.subprocess.run")
    def test_invalid_json(self, mock_run, mock_ensure):
        mock_ensure.return_value = "/usr/local/bin/grype"
        mock_run.return_value = MagicMock(stdout="not-json")
        with pytest.raises(ToolError, match="grype produced invalid"):
            run_grype("alpine:3.20")
