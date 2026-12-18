"""Tests for the trufflehog subprocess wrapper."""

import base64
import json
import subprocess
from unittest.mock import MagicMock, patch

import pytest

from regis.core.domain.errors import ToolError
from regis.adapters.driven.tools.trufflehog import run_trufflehog


def _missing(_name):
    raise ToolError("trufflehog not found")


# NDJSON: one finding per line, plus a blank line that must be ignored.
_NDJSON = (
    '{"DetectorName": "AWS", "Verified": true, "Redacted": "AKIA...", '
    '"SourceMetadata": {"Data": {"Docker": {"layer": "sha256:abc"}}}}\n'
    "\n"
    '{"DetectorName": "Generic", "Verified": false, "Redacted": "xyz...", '
    '"SourceMetadata": {"Data": {"Docker": {"layer": "sha256:def"}}}}\n'
)


class TestRunTrufflehog:
    def test_not_found(self):
        with patch("regis.adapters.driven.tools.trufflehog.ensure_tool", _missing):
            with pytest.raises(ToolError, match="not found"):
                run_trufflehog("alpine:3.20")

    @patch("regis.adapters.driven.tools.trufflehog.ensure_tool")
    @patch("regis.adapters.driven.tools.trufflehog.subprocess.run")
    def test_parses_ndjson_ignoring_blank_lines(self, mock_run, mock_ensure):
        mock_ensure.return_value = "/usr/local/bin/trufflehog"
        mock_run.return_value = MagicMock(stdout=_NDJSON, returncode=0)

        findings = run_trufflehog("alpine:3.20")
        assert len(findings) == 2
        assert findings[0]["DetectorName"] == "AWS"

        args = mock_run.call_args[0][0]
        assert args[0] == "/usr/local/bin/trufflehog"
        assert "docker" in args and "--json" in args
        assert "--image" in args

    @patch("regis.adapters.driven.tools.trufflehog.ensure_tool")
    @patch("regis.adapters.driven.tools.trufflehog.subprocess.run")
    def test_nonzero_exit_with_findings_is_not_an_error(self, mock_run, mock_ensure):
        # trufflehog exits non-zero (e.g. 183) when secrets are found with --fail.
        mock_ensure.return_value = "/usr/local/bin/trufflehog"
        mock_run.return_value = MagicMock(stdout=_NDJSON, returncode=183)
        findings = run_trufflehog("alpine:3.20")
        assert len(findings) == 2

    @patch("regis.adapters.driven.tools.trufflehog.ensure_tool")
    @patch("regis.adapters.driven.tools.trufflehog.subprocess.run")
    def test_invalid_json_line_raises(self, mock_run, mock_ensure):
        mock_ensure.return_value = "/usr/local/bin/trufflehog"
        mock_run.return_value = MagicMock(stdout="not-json\n", returncode=0)
        with pytest.raises(ToolError, match="trufflehog produced invalid"):
            run_trufflehog("alpine:3.20")

    @patch("regis.adapters.driven.tools.trufflehog.ensure_tool")
    @patch("regis.adapters.driven.tools.trufflehog.subprocess.run")
    def test_timeout_raises_tool_error(self, mock_run, mock_ensure):
        mock_ensure.return_value = "/usr/local/bin/trufflehog"
        mock_run.side_effect = subprocess.TimeoutExpired(cmd="trufflehog", timeout=300)
        with pytest.raises(ToolError, match="trufflehog timed out after 300s"):
            run_trufflehog("alpine:3.20")

    @patch("regis.adapters.driven.tools.trufflehog.ensure_tool")
    @patch("regis.adapters.driven.tools.trufflehog.subprocess.run")
    def test_regis_env_not_forwarded_without_explicit_creds(
        self, mock_run, mock_ensure, monkeypatch
    ):
        """The global pair is scoped upstream (auth.py); the wrapper never reads it."""
        mock_ensure.return_value = "/usr/local/bin/trufflehog"
        mock_run.return_value = MagicMock(stdout="", returncode=0)
        monkeypatch.setenv("REGIS_USERNAME", "envuser")
        monkeypatch.setenv("REGIS_PASSWORD", "envpass")

        run_trufflehog("ghcr.io/acme/app:1.0")

        assert "DOCKER_CONFIG" not in mock_run.call_args[1]["env"]

    @patch("regis.adapters.driven.tools.trufflehog.ensure_tool")
    @patch("regis.adapters.driven.tools.trufflehog.subprocess.run")
    def test_credentials_written_to_temp_docker_config(self, mock_run, mock_ensure):
        mock_ensure.return_value = "/usr/local/bin/trufflehog"
        captured = {}

        def _capture(*args, **kwargs):
            # Read the temp config the wrapper created before it is cleaned up.
            cfg_dir = kwargs["env"]["DOCKER_CONFIG"]
            with open(f"{cfg_dir}/config.json", encoding="utf-8") as fh:
                captured["config"] = fh.read()
            return MagicMock(stdout="", returncode=0)

        mock_run.side_effect = _capture
        run_trufflehog("ghcr.io/acme/app:1.0", username="u", password="p")

        # Assert on the parsed structure (exact auths key + round-tripped
        # credentials), not a substring of the raw config text.
        config = json.loads(captured["config"])
        assert set(config["auths"]) == {"ghcr.io"}
        auth = config["auths"]["ghcr.io"]["auth"]
        assert base64.b64decode(auth).decode() == "u:p"
