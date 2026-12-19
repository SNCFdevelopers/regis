"""`regis analyze --playbook` runs the analyzers the playbook reads."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from regis.adapters.driving.cli.cli import main
from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.context import AnalysisContext

_PATCH = "regis.adapters.driving.cli.commands.analyze"


def _dummy(name: str) -> type[BaseAnalyzer]:
    class Dummy(BaseAnalyzer):
        def analyze(self, ctx: AnalysisContext) -> dict:
            return {"analyzer": name, "repository": ctx.image.repository}

        def validate(self, report: dict) -> None:
            pass

    Dummy.name = name
    return Dummy


def _playbook(tmp_path: Path, spec: str) -> str:
    path = tmp_path / "playbook.yaml"
    path.write_text(
        "apiVersion: regis.io/v1alpha1\nkind: Playbook\n"
        "metadata:\n  name: test\n  labels:\n"
        "    app.kubernetes.io/version: 1.0.0\nspec:\n" + spec,
        encoding="utf-8",
    )
    return str(path)


def _ran(output: str) -> list[str]:
    return sorted(
        line.split()[1] for line in output.splitlines() if line.startswith("  ✓ ")
    )


@pytest.fixture
def invoke(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Run `regis analyze nginx:latest` with three dummy analyzers a, b and c."""
    with (
        patch(f"{_PATCH}.RegistryClient") as client,
        patch(f"{_PATCH}._discover_analyzers") as discover,
    ):
        discover.return_value = {name: _dummy(name) for name in "abc"}
        client.return_value.get_digest.return_value = None
        monkeypatch.chdir(tmp_path)

        def _invoke(*args: str):
            return CliRunner().invoke(main, ["analyze", "nginx:latest", *args])

        yield _invoke


# A badge condition is enough to read analyzer ``a``; it needs no criterion template.
_READS_A = (
    "  badges:\n    - slug: b\n      scope: A\n      value: x\n      class: success\n"
    "      condition: has(results.a.repository)\n"
)


def test_playbook_selects_the_analyzers_it_reads(invoke, tmp_path: Path) -> None:
    result = invoke("--playbook", _playbook(tmp_path, _READS_A))
    assert result.exit_code == 0, result.output
    assert _ran(result.output) == ["a"]
    assert "Leaving out 2 analyzer(s) that no playbook reads: b, c." in result.output


def test_declared_analyzers_run(invoke, tmp_path: Path) -> None:
    result = invoke("--playbook", _playbook(tmp_path, _READS_A + "  analyzers: [c]\n"))
    assert result.exit_code == 0, result.output
    assert _ran(result.output) == ["a", "c"]


def test_without_playbook_everything_runs(invoke) -> None:
    result = invoke()
    assert result.exit_code == 0, result.output
    assert _ran(result.output) == ["a", "b", "c"]
    assert "Leaving out" not in result.output


def test_analyzer_option_wins_over_the_playbook(invoke, tmp_path: Path) -> None:
    result = invoke("--playbook", _playbook(tmp_path, _READS_A), "-a", "a", "-a", "b")
    assert result.exit_code == 0, result.output
    assert _ran(result.output) == ["a", "b"]
    assert "Leaving out" not in result.output


def test_skip_removes_from_the_selection(invoke, tmp_path: Path) -> None:
    spec = _READS_A + "  analyzers: [b]\n"
    result = invoke("--playbook", _playbook(tmp_path, spec), "--skip", "b")
    assert result.exit_code == 0, result.output
    assert _ran(result.output) == ["a"]


def test_unknown_analyzer_in_the_playbook_is_ignored(invoke, tmp_path: Path) -> None:
    spec = _READS_A + "  analyzers: [not-installed]\n"
    result = invoke("--playbook", _playbook(tmp_path, spec))
    assert result.exit_code == 0, result.output
    assert _ran(result.output) == ["a"]


def test_unreadable_playbook_fails_before_any_analyzer(invoke, tmp_path: Path) -> None:
    result = invoke("--playbook", str(tmp_path / "missing.yaml"))
    assert result.exit_code != 0
    assert "Failed to read playbook" in result.output
    assert _ran(result.output) == []


def test_non_string_analyzer_is_refused_by_the_schema(invoke, tmp_path: Path) -> None:
    result = invoke("--playbook", _playbook(tmp_path, "  analyzers: [1]\n"))
    assert result.exit_code != 0
    assert "failed schema validation" in result.output


def test_metadata_always_runs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A malformed --meta still exits 3 when the playbook reads another analyzer."""
    from regis.core.domain.analyzers.metadata import MetadataAnalyzer

    schema = tmp_path / "meta.schema.json"
    schema.write_text(
        '{"type": "object", "required": ["team"], '
        '"properties": {"team": {"type": "string"}}}',
        encoding="utf-8",
    )
    with (
        patch(f"{_PATCH}.RegistryClient") as client,
        patch(f"{_PATCH}._discover_analyzers") as discover,
    ):
        discover.return_value = {"a": _dummy("a"), "metadata": MetadataAnalyzer}
        client.return_value.get_digest.return_value = None
        monkeypatch.chdir(tmp_path)
        result = CliRunner().invoke(
            main,
            [
                "analyze",
                "nginx:latest",
                "--playbook",
                _playbook(tmp_path, _READS_A),
                "--meta",
                "other=x",
                "--meta-schema",
                str(schema),
            ],
        )
    assert result.exit_code == 3, result.output


def test_rule_provider_selects_its_analyzer(tmp_path: Path, monkeypatch) -> None:
    """End to end with a real criterion: the rule's provider runs, nothing else."""
    spec = "  rules:\n    - provider: oci\n      criterion: user-blacklist\n"
    with (
        patch(f"{_PATCH}.RegistryClient") as client,
        patch(f"{_PATCH}._discover_analyzers") as discover,
    ):
        discover.return_value = {"oci": _dummy("oci"), "size": _dummy("size")}
        client.return_value.get_digest.return_value = None
        monkeypatch.chdir(tmp_path)
        result = CliRunner().invoke(
            main, ["analyze", "nginx:latest", "--playbook", _playbook(tmp_path, spec)]
        )
    assert result.exit_code == 0, result.output
    assert _ran(result.output) == ["oci"]


def test_playbook_that_reads_nothing_says_so(invoke, tmp_path: Path) -> None:
    result = invoke("--playbook", _playbook(tmp_path, "  analyzers: []\n"))
    assert result.exit_code != 0
    assert "The playbooks read no installed analyzer" in result.output


_READS_B = _READS_A.replace("results.a.", "results.b.")


def test_cache_is_served_when_it_covers_the_selection(invoke, tmp_path: Path) -> None:
    playbook = _playbook(tmp_path, _READS_A)
    assert invoke("--playbook", playbook).exit_code == 0
    result = invoke("--playbook", playbook, "--cache")
    assert result.exit_code == 0, result.output
    assert "Using cached report" in result.output
    assert _ran(result.output) == []


def test_cache_from_another_playbook_is_not_served(invoke, tmp_path: Path) -> None:
    assert invoke("--playbook", _playbook(tmp_path, _READS_A)).exit_code == 0
    result = invoke("--playbook", _playbook(tmp_path, _READS_B), "--cache")
    assert result.exit_code == 0, result.output
    assert "lacks b: analyzing again." in result.output
    assert _ran(result.output) == ["b"]


def test_cache_off_the_report_schema_is_not_served(invoke, tmp_path: Path) -> None:
    playbook = _playbook(tmp_path, _READS_A)
    assert invoke("--playbook", playbook).exit_code == 0
    (cached,) = tmp_path.rglob("report.json")
    report = json.loads(cached.read_text(encoding="utf-8"))
    del report["request"]["timestamp"]
    cached.write_text(json.dumps(report), encoding="utf-8")
    result = invoke("--playbook", playbook, "--cache")
    assert result.exit_code == 0, result.output
    assert "does not match the report schema" in result.output
    assert _ran(result.output) == ["a"]


def test_playbook_is_loaded_once(invoke, tmp_path: Path) -> None:
    """The copy that selects the analyzers is the copy that judges."""
    from regis.core.domain.playbook import engine

    with patch.object(engine, "load_playbook", wraps=engine.load_playbook) as load:
        result = invoke("--playbook", _playbook(tmp_path, _READS_A))
    assert result.exit_code == 0, result.output
    assert load.call_count == 1


def test_partial_cache_is_not_served_to_the_default_playbook(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A report cached under a small playbook lacks what the default one reads."""
    with (
        patch(f"{_PATCH}.RegistryClient") as client,
        patch(f"{_PATCH}._discover_analyzers") as discover,
    ):
        discover.return_value = {"a": _dummy("a"), "oci": _dummy("oci")}
        client.return_value.get_digest.return_value = None
        monkeypatch.chdir(tmp_path)
        small = _playbook(tmp_path, _READS_A)
        first = CliRunner().invoke(main, ["analyze", "nginx:latest", "-p", small])
        assert _ran(first.output) == ["a"]

        unjudged = CliRunner().invoke(main, ["analyze", "nginx:latest", "--cache"])
        judged = CliRunner().invoke(
            main, ["analyze", "nginx:latest", "--cache", "--evaluate"]
        )
    # Without a playbook to evaluate, the cached report is emitted as it is.
    assert "Using cached report" in unjudged.output
    assert "lacks oci: analyzing again." in judged.output
    assert _ran(judged.output) == ["a", "oci"]
