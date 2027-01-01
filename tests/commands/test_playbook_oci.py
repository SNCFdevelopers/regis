"""`--playbook oci://…` on evaluate and analyze, and `regis playbook push`."""

from __future__ import annotations

import json
import shutil
from importlib import resources
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from regis.adapters.driven.playbook.oci import FetchedPlaybook
from regis.adapters.driving.cli.cli import main
from regis.core.domain.errors import PlaybookError, UntrustedPlaybookError

URI = "oci://registry.example.com/playbooks/default:1.0.0"
DIGEST = "sha256:" + "a" * 64
KEY = {"key": "sha256:" + "b" * 64}
REPORT = Path(__file__).parent.parent / "fixtures" / "report.v3.json"


class FakeStore:
    def __init__(self, bundle: Path, signer: Any = KEY, error: Exception | None = None):
        self.bundle = bundle
        self.signer = signer
        self.error = error
        self.fetched: list[tuple[str, bool]] = []
        self.pushed: list[tuple[Path, str, dict[str, Any]]] = []

    def fetch(self, uri: str, *, allow_unsigned: bool = False) -> FetchedPlaybook:
        self.fetched.append((uri, allow_unsigned))
        if self.error:
            raise self.error
        source: dict[str, Any] = {"uri": uri, "digest": DIGEST, "signer": self.signer}
        if self.signer is None:
            source["unsigned_allowed"] = True
        return FetchedPlaybook(self.bundle, source)

    def push(self, directory: Path, uri: str, playbook: dict[str, Any]) -> str:
        if self.error:
            raise self.error
        self.pushed.append((directory, uri, playbook))
        return DIGEST


@pytest.fixture
def bundle(tmp_path: Path) -> Path:
    target = tmp_path / "sha256-aaa"
    shutil.copytree(str(resources.files("regis") / "playbooks" / "default"), target)
    return target


def _use(monkeypatch, store: FakeStore) -> None:
    monkeypatch.setattr(
        "regis.adapters.driving.cli.composition.build_playbook_store", lambda: store
    )


def _evaluate(tmp_path: Path, *extra: str):
    return CliRunner().invoke(
        main,
        ["evaluate", str(REPORT), "-p", URI, "-D", str(tmp_path / "out"), *extra],
    )


def test_evaluate_reports_the_source_of_a_signed_playbook(
    monkeypatch, tmp_path, bundle
):
    store = FakeStore(bundle)
    _use(monkeypatch, store)
    result = _evaluate(tmp_path)
    assert result.exit_code == 0, result.output
    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert report["playbooks"][0]["source"] == {
        "uri": URI,
        "digest": DIGEST,
        "signer": KEY,
    }
    assert "signed by sha256:" in result.output
    assert f"Evaluating playbook: {URI}" in result.output
    assert store.fetched == [(URI, False)]


def test_evaluate_exits_4_on_an_untrusted_playbook(monkeypatch, tmp_path, bundle):
    _use(
        monkeypatch, FakeStore(bundle, error=UntrustedPlaybookError("nobody signed it"))
    )
    result = _evaluate(tmp_path)
    assert result.exit_code == 4
    assert "nobody signed it" in result.output
    assert not (tmp_path / "out").exists()


def test_evaluate_turns_a_pull_failure_into_an_error(monkeypatch, tmp_path, bundle):
    _use(monkeypatch, FakeStore(bundle, error=PlaybookError("registry down")))
    result = _evaluate(tmp_path)
    assert result.exit_code == 1
    assert "registry down" in result.output


def test_evaluate_allows_an_unsigned_playbook_and_says_so(
    monkeypatch, tmp_path, bundle
):
    store = FakeStore(bundle, signer=None)
    _use(monkeypatch, store)
    result = _evaluate(tmp_path, "--allow-unsigned-playbook")
    assert result.exit_code == 0, result.output
    assert store.fetched == [(URI, True)]
    assert "--allow-unsigned-playbook" in result.output
    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert report["playbooks"][0]["source"]["unsigned_allowed"] is True


def test_evaluate_refuses_an_invalid_pulled_bundle(monkeypatch, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "playbook.yaml").write_text("apiVersion: regis.io/v1alpha1\nkind: Nope\n")
    _use(monkeypatch, FakeStore(empty))
    result = _evaluate(tmp_path)
    assert result.exit_code == 1
    assert "Failed to load playbook" in result.output


def test_analyze_rerun_carries_the_source(monkeypatch, tmp_path, bundle):
    _use(monkeypatch, FakeStore(bundle))
    report_dir = tmp_path / "r"
    report_dir.mkdir()
    shutil.copy(REPORT, report_dir / "report.json")
    result = CliRunner().invoke(
        main,
        ["analyze", "--rerun", "metadata", "--report", str(report_dir), "-p", URI],
    )
    assert result.exit_code == 0, result.output
    report = json.loads((report_dir / "report.json").read_text())
    assert report["playbooks"][0]["source"]["digest"] == DIGEST


def test_push_validates_then_pushes(monkeypatch, tmp_path, bundle):
    store = FakeStore(bundle)
    _use(monkeypatch, store)
    result = CliRunner().invoke(main, ["playbook", "push", str(bundle), URI])
    assert result.exit_code == 0, result.output
    assert store.pushed[0][2]["slug"] == "default"
    assert result.stdout == f"oci://registry.example.com/playbooks/default@{DIGEST}\n"
    assert "cosign sign registry.example.com/playbooks/default@" in result.stderr


def test_push_refuses_an_invalid_playbook(monkeypatch, tmp_path, bundle):
    store = FakeStore(bundle)
    _use(monkeypatch, store)
    (bundle / "playbook.yaml").write_text(
        "apiVersion: regis.io/v1alpha1\nkind: Playbook\nmetadata: {}\nspec: {}\n"
    )
    result = CliRunner().invoke(main, ["playbook", "push", str(bundle), URI])
    assert result.exit_code == 1
    assert "is invalid" in result.output
    assert store.pushed == []


def test_push_refuses_a_bad_api_version(monkeypatch, tmp_path, bundle):
    _use(monkeypatch, FakeStore(bundle))
    (bundle / "playbook.yaml").write_text("kind: Playbook\n")
    result = CliRunner().invoke(main, ["playbook", "push", str(bundle), URI])
    assert result.exit_code == 1
    assert "apiVersion" in result.output


def test_push_refuses_an_unreadable_playbook(monkeypatch, tmp_path, bundle):
    _use(monkeypatch, FakeStore(bundle))
    (bundle / "playbook.yaml").unlink()
    result = CliRunner().invoke(main, ["playbook", "push", str(bundle), URI])
    assert result.exit_code == 1
    assert "Failed to load playbook" in result.output


@pytest.mark.parametrize("content", ["not json", '{"type": 12}'])
def test_push_refuses_an_invalid_meta_schema(monkeypatch, tmp_path, bundle, content):
    store = FakeStore(bundle)
    _use(monkeypatch, store)
    (bundle / "meta.schema.json").write_text(content)
    result = CliRunner().invoke(main, ["playbook", "push", str(bundle), URI])
    assert result.exit_code == 1
    assert "not a valid JSON Schema" in result.output
    assert store.pushed == []


def test_push_reports_a_store_failure(monkeypatch, tmp_path, bundle):
    _use(monkeypatch, FakeStore(bundle, error=PlaybookError("cannot push")))
    result = CliRunner().invoke(main, ["playbook", "push", str(bundle), URI])
    assert result.exit_code == 1
    assert "cannot push" in result.output


def test_build_playbook_store():
    from regis.adapters.driven.playbook.oci import OciPlaybookStore
    from regis.adapters.driving.cli.composition import build_playbook_store

    assert isinstance(build_playbook_store(), OciPlaybookStore)
