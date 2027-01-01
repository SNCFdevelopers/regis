"""Tests for the click-free core playbook runner + validator."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import responses

from regis.adapters.driven.report.sarif import build_sarif
from regis.core.application.playbook_runner import (
    SCHEMAS_BASE_URI,
    load_playbooks,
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
def test_run_playbooks_refuses_a_url():
    """An https:// playbook is refused: it brings no integrity nor publisher."""
    with pytest.raises(PlaybookError, match="regis playbook push"):
        run_playbooks(("https://example.com/playbook.yaml",), _envelope())
    assert not responses.calls


def test_load_playbooks_attaches_the_source_of_a_pulled_playbook(tmp_path):
    """A playbook pulled from a registry carries where it came from to its result."""
    import shutil
    from importlib import resources

    bundle = tmp_path / "sha256-abc"
    shutil.copytree(str(resources.files("regis") / "playbooks" / "default"), bundle)
    source = {
        "uri": "oci://r.example/p:1",
        "digest": "sha256:" + "a" * 64,
        "signer": {"key": "sha256:" + "b" * 64},
    }
    loaded = load_playbooks((str(bundle),), {str(bundle): source})
    report = run_playbooks((str(bundle),), _envelope(), preloaded=loaded)
    assert report["playbooks"][0]["source"] == source


def test_each_sarif_run_binds_one_playbook_to_its_own_hash(tmp_path):
    """With several playbooks, no run mixes the rules of one with the hash of another."""
    paths = []
    for name, slugs in (("first", ["a", "b"]), ("second", ["c"])):
        rules = [
            {"provider": "core", "criterion": "registry-domain-whitelist", "slug": slug}
            for slug in slugs
        ]
        path = tmp_path / f"{name}.yaml"
        path.write_text(
            json.dumps(
                {
                    "apiVersion": "regis.io/v1alpha1",
                    "kind": "Playbook",
                    "metadata": {
                        "name": name,
                        "labels": {"app.kubernetes.io/version": "1.0.0"},
                    },
                    "spec": {"rules": rules},
                }
            ),
            encoding="utf-8",
        )
        paths.append(str(path))

    report = run_playbooks(tuple(paths), _envelope())

    first, second = report["playbooks"]
    assert first["ruleset_hash"] != second["ruleset_hash"]
    assert [
        (
            run["properties"]["ruleset_hash"],
            [rule["id"] for rule in run["tool"]["driver"]["rules"]],
            run["results"][0]["properties"]["evaluated"],
        )
        for run in build_sarif(report)["runs"]
    ] == [
        (first["ruleset_hash"], ["a", "b", "regis-evaluated"], 2),
        (second["ruleset_hash"], ["c", "regis-evaluated"], 1),
    ]
