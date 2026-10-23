"""Tests for the click-free core playbook runner + validator."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import responses

from regis.core.application.playbook_runner import (
    SCHEMAS_BASE_URI,
    run_playbooks,
    validate_report,
)
from regis.core.domain.errors import PlaybookError

_REPORT = json.loads(
    (Path(__file__).parent.parent / "fixtures" / "report.v3.json").read_text(
        encoding="utf-8"
    )
)


def _envelope() -> dict:
    # a minimal analyzer envelope (results-only) the default playbook can evaluate
    return {
        k: v
        for k, v in _REPORT.items()
        if k in ("schemaVersion", "version", "request", "results", "metadata")
    }


def test_run_playbooks_default_playbook_adds_playbooks_key():
    out = run_playbooks((), _envelope())
    assert "playbooks" in out and out["playbooks"]


def test_run_playbooks_invokes_on_progress():
    seen: list[str] = []
    run_playbooks((), _envelope(), on_progress=seen.append)
    assert seen  # at least one progress message


def test_run_playbooks_unknown_path_raises_playbook_error():
    with pytest.raises(PlaybookError):
        run_playbooks(("/no/such/playbook.yaml",), _envelope())


def test_validate_report_raises_playbook_error_on_invalid():
    with pytest.raises(PlaybookError):
        validate_report({"not": "a regis report"})


def test_schema_ids_share_the_registered_base_uri():
    """A schema ``$id`` on GitHub and ``SCHEMAS_BASE_URI`` must move together."""
    schemas = Path(__file__).parents[2] / "regis" / "schemas"
    github_ids = {
        path.relative_to(schemas).as_posix(): schema_id
        for path in schemas.rglob("*.json")
        if (
            schema_id := json.loads(path.read_text(encoding="utf-8")).get("$id", "")
        ).startswith("https://raw.githubusercontent.com/")
    }
    assert github_ids, "no GitHub-hosted $id found under regis/schemas"
    stray = {
        rel: schema_id
        for rel, schema_id in github_ids.items()
        if not schema_id.startswith(SCHEMAS_BASE_URI)
    }
    assert not stray, f"$id outside {SCHEMAS_BASE_URI}: {stray}"


@responses.activate
def test_run_playbooks_refuses_plain_http_before_any_request():
    with pytest.raises(PlaybookError, match="http://example.com/playbook.yaml"):
        run_playbooks(("http://example.com/playbook.yaml",), _envelope())
    assert not responses.calls


@responses.activate
def test_run_playbooks_download_failure_is_a_playbook_error():
    """A 404 on a remote playbook is a user-facing error, not a traceback."""
    url = "https://example.com/missing.yaml"
    responses.add(responses.GET, url, status=404)
    with pytest.raises(PlaybookError, match="Failed to download playbook from"):
        run_playbooks((url,), _envelope())
