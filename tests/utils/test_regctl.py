"""Tests for the shared regctl subprocess wrapper."""

from __future__ import annotations

import base64
import json
import os
import subprocess
from unittest.mock import MagicMock, patch

import pytest

from regis.adapters.driven.registry.client import RegistryClient
from regis.core.domain.errors import RegistryError
from regis.adapters.driven.tools import regctl as mod
from regis.adapters.driven.tools.regctl import image_ref, run_regctl


@pytest.fixture(autouse=True)
def _stub_ensure_tool(monkeypatch):
    """Pin ensure_tool to the bare 'regctl' name so the cmd[0] assertions hold."""
    monkeypatch.setattr(
        "regis.adapters.driven.tools.regctl.ensure_tool", lambda _name: "regctl"
    )


def _client(username=None, password=None, registry="docker.io"):
    c = MagicMock(spec=RegistryClient)
    c.registry = registry
    c.username = username
    c.password = password
    return c


def test_image_ref_tag():
    assert (
        image_ref("docker.io", "library/alpine", "3.20")
        == "docker.io/library/alpine:3.20"
    )


def test_image_ref_digest_uses_at_separator():
    ref = image_ref("docker.io", "library/alpine", "sha256:abc")
    assert ref == "docker.io/library/alpine@sha256:abc"


def test_image_ref_normalizes_dockerhub():
    assert (
        image_ref("registry-1.docker.io", "library/alpine", "3.20")
        == "docker.io/library/alpine:3.20"
    )


@patch("regis.adapters.driven.tools.regctl.subprocess.run")
def test_run_regctl_no_creds(mock_run):
    mock_run.return_value = subprocess.CompletedProcess([], 0, stdout="OUT", stderr="")
    out = run_regctl(_client(), ["tag", "ls", "docker.io/library/alpine"])
    assert out == "OUT"
    cmd = mock_run.call_args.args[0]
    assert cmd[0] == "regctl"
    assert "--host" not in cmd


@patch("regis.adapters.driven.tools.regctl.subprocess.run")
def test_run_regctl_creds_never_on_argv(mock_run):
    """Credentials travel through a per-call DOCKER_CONFIG, never the command line."""
    captured: dict = {}

    def _side_effect(cmd, **kwargs):
        config_path = os.path.join(kwargs["env"]["DOCKER_CONFIG"], "config.json")
        with open(config_path, encoding="utf-8") as fh:
            captured["auth"] = json.load(fh)["auths"]["docker.io"]["auth"]
        return subprocess.CompletedProcess(cmd, 0, stdout="OUT", stderr="")

    mock_run.side_effect = _side_effect
    run_regctl(_client("alice", "s3cret"), ["tag", "ls", "x"])

    cmd = mock_run.call_args.args[0]
    assert "--host" not in cmd
    assert not any("s3cret" in arg for arg in cmd)
    assert base64.b64decode(captured["auth"]).decode() == "alice:s3cret"
    assert not os.path.exists(mock_run.call_args.kwargs["env"]["DOCKER_CONFIG"])


@patch("regis.adapters.driven.tools.regctl.subprocess.run")
def test_run_regctl_comma_password_uses_docker_config(mock_run):
    captured: dict = {}

    def _side_effect(cmd, **kwargs):
        env = kwargs["env"]
        config_path = os.path.join(env["DOCKER_CONFIG"], "config.json")
        with open(config_path, encoding="utf-8") as fh:
            config = json.load(fh)
        captured["auth"] = config["auths"]["docker.io"]["auth"]
        return subprocess.CompletedProcess(cmd, 0, stdout="OUT", stderr="")

    mock_run.side_effect = _side_effect
    run_regctl(_client("alice", "pa,ss"), ["tag", "ls", "x"])

    cmd = mock_run.call_args.args[0]
    env = mock_run.call_args.kwargs["env"]
    assert "--host" not in cmd
    assert "DOCKER_CONFIG" in env
    # Verify the config.json contained the correct base64-encoded credential.
    decoded = base64.b64decode(captured["auth"]).decode()
    assert decoded == "alice:pa,ss"


@patch(
    "regis.adapters.driven.tools.regctl.subprocess.run", side_effect=FileNotFoundError()
)
def test_run_regctl_missing_binary_raises(mock_run):
    with pytest.raises(RegistryError, match="regctl not found"):
        run_regctl(_client(), ["version"])


@patch(
    "regis.adapters.driven.tools.regctl.subprocess.run",
    side_effect=subprocess.TimeoutExpired(cmd="regctl", timeout=60),
)
def test_run_regctl_timeout_raises_registry_error(mock_run):
    with pytest.raises(RegistryError, match="timed out"):
        run_regctl(_client(), ["version"])


@patch("regis.adapters.driven.tools.regctl.subprocess.run")
def test_run_regctl_comma_password_temp_dir_cleaned_up(mock_run):
    """The temp DOCKER_CONFIG dir must be removed after run_regctl returns."""
    recorded_dir: list[str] = []

    def _side_effect(cmd, **kwargs):
        recorded_dir.append(kwargs["env"]["DOCKER_CONFIG"])
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    mock_run.side_effect = _side_effect
    run_regctl(_client("alice", "pa,ss"), ["tag", "ls", "x"])

    assert recorded_dir, "side_effect was not called"
    assert not os.path.exists(recorded_dir[0]), "temp dir was not cleaned up"


def test_run_regctl_ensure_tool_failure_raises_registry_error(monkeypatch):
    """ToolError from ensure_tool is re-raised as RegistryError (choice-b contract)."""
    from regis.core.domain.errors import ToolError

    def _boom(_name):
        raise ToolError("regctl not found")

    monkeypatch.setattr("regis.adapters.driven.tools.regctl.ensure_tool", _boom)
    client = _client()
    with pytest.raises(RegistryError, match="regctl not found"):
        run_regctl(client, ["tag", "ls", "docker.io/library/nginx"])


def test_run_regctl_copy_builds_image_copy_args(monkeypatch):
    captured = {}

    def fake_run_regctl(client, args, timeout=60):
        captured["registry"] = client.registry
        captured["username"] = client.username
        captured["password"] = client.password
        captured["args"] = args
        captured["timeout"] = timeout
        return ""

    monkeypatch.setattr(mod, "run_regctl", fake_run_regctl)
    mod.run_regctl_copy(
        "docker.io/library/nginx:1.27",
        "/tmp/layout-x",
        "docker.io",
        "alice",
        "s3cret",
        "linux/amd64",
    )
    assert captured["registry"] == "docker.io"
    assert captured["username"] == "alice"
    assert captured["password"] == "s3cret"
    assert captured["args"] == [
        "image",
        "copy",
        "--platform",
        "linux/amd64",
        "docker.io/library/nginx:1.27",
        "ocidir:///tmp/layout-x:regis",
    ]
    assert captured["timeout"] == 300


def test_run_regctl_raises_registry_error_on_nonzero_exit(monkeypatch):
    from regis.core.domain.errors import RegistryError

    monkeypatch.setattr(mod, "ensure_tool", lambda name: "/usr/bin/regctl")

    def boom(*a, **k):
        raise mod.subprocess.CalledProcessError(
            returncode=1, cmd="regctl", stderr="denied"
        )

    monkeypatch.setattr(mod.subprocess, "run", boom)
    creds = mod._RegctlCreds("docker.io", None, None)
    with pytest.raises(RegistryError, match="denied") as excinfo:
        mod.run_regctl(creds, ["image", "copy", "x", "y"])
    # CalledProcessError.__str__ embeds the full argv: never chain it into
    # the traceback a user may see.
    assert excinfo.value.__cause__ is None
    assert excinfo.value.__suppress_context__


def test_run_regctl_copy_omits_platform_when_none(monkeypatch):
    captured = {}

    def fake(client, args, timeout=60):
        captured["args"] = args
        captured["timeout"] = timeout

    monkeypatch.setattr(mod, "run_regctl", fake)
    mod.run_regctl_copy("docker.io/x:1", "/tmp/l", "docker.io")
    assert "--platform" not in captured["args"]
    assert captured["args"] == [
        "image",
        "copy",
        "docker.io/x:1",
        "ocidir:///tmp/l:regis",
    ]
    assert captured["timeout"] == 300


@patch("regis.adapters.driven.tools.regctl.subprocess.run")
def test_run_regctl_bytes_keeps_stdout_as_served(mock_run):
    mock_run.return_value = MagicMock(stdout=b"\x00\xff")
    assert mod.run_regctl_bytes(_client(), ["blob", "get", "r", "d"]) == b"\x00\xff"
    assert mock_run.call_args.kwargs["text"] is False


@patch("regis.adapters.driven.tools.regctl.subprocess.run")
def test_run_regctl_bytes_decodes_stderr_on_failure(mock_run):
    mock_run.side_effect = subprocess.CalledProcessError(
        1, ["regctl"], stderr=b"denied"
    )
    with pytest.raises(RegistryError, match="regctl failed: denied"):
        mod.run_regctl_bytes(_client(), ["blob", "get", "r", "d"])
