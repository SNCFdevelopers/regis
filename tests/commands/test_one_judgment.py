"""The same results and playbooks give the same verdict and exit code on every path."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from click.testing import CliRunner, Result

from regis.adapters.driving.cli.cli import main
from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.analyzers.metadata import MetadataAnalyzer

_CLI = "regis.adapters.driving.cli.commands.analyze"
PATHS = ("fresh", "cache", "rerun")


class _Size(BaseAnalyzer):
    name = "size"
    runs = 0

    def analyze(self, ctx: Any) -> dict:
        _Size.runs += 1
        return {"analyzer": "size", "layer_count": 5}

    def validate(self, report: dict) -> None:
        pass


def _playbook(root: Path, name: str, registry: str) -> str:
    """Write a playbook of one rule that accepts the images of *registry*."""
    path = root / f"{name}.yaml"
    path.write_text(
        "apiVersion: regis.io/v1alpha1\nkind: Playbook\n"
        f"metadata:\n  name: {name}\n  labels:\n"
        "    app.kubernetes.io/version: 1.0.0\n"
        "spec:\n  rules:\n    - provider: core\n"
        "      criterion: registry-domain-whitelist\n"
        f"      slug: {name}-rule\n      level: critical\n"
        f"      options:\n        domains: [{registry}]\n"
        "  analyzers: [size]\n",
        encoding="utf-8",
    )
    return str(path)


class _Run:
    """Reach a verdict by one path; the report ends up in ``out/report.json``."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.out = root / "out"
        self.lax = _playbook(root, "lax", "registry-1.docker.io")
        self.strict = _playbook(root, "strict", "other.test")
        self.schema = root / "team.schema.json"
        self.schema.write_text(
            '{"type": "object", "required": ["team"],'
            ' "properties": {"team": {"type": "string"}}}',
            encoding="utf-8",
        )

    def analyze(self, *args: str) -> Result:
        return CliRunner().invoke(
            main,
            ["analyze", "nginx:latest", "-D", str(self.out)]
            + ["-o", "report.{format}", *args],
        )

    def by(self, path: str, *args: str) -> Result:
        if path == "fresh":
            return self.analyze(*args)
        # An earlier run, under another playbook and other metadata.
        earlier = self.analyze("-p", self.lax, "--meta", "team=earlier")
        assert earlier.exit_code == 0, earlier.output
        if path == "cache":
            result = self.analyze("--cache", *args)
            assert "Using cached report" in result.output, result.output
            return result
        return CliRunner().invoke(
            main,
            ["analyze", "nginx:latest", "--rerun", "size"]
            + ["--report", str(self.out), *args],
        )

    @property
    def report(self) -> dict[str, Any]:
        return json.loads((self.out / "report.json").read_text(encoding="utf-8"))


@pytest.fixture
def run(tmp_path: Path):
    with (
        patch(f"{_CLI}.RegistryClient") as client,
        patch(
            f"{_CLI}._discover_analyzers",
            return_value={"size": _Size, "metadata": MetadataAnalyzer},
        ),
    ):
        client.return_value.get_digest.return_value = "sha256:" + "a" * 64
        yield _Run(tmp_path)


@pytest.mark.parametrize("path", PATHS)
class TestEveryPath:
    def test_a_breach_fails_the_call(self, run: _Run, path: str) -> None:
        result = run.by(path, "-p", run.strict, "--fail")
        assert result.exit_code == 1, result.output
        assert "1 rule breaches" in result.output
        assert "- strict-rule (strict)" in result.output

    def test_a_breach_passes_without_fail(self, run: _Run, path: str) -> None:
        assert run.by(path, "-p", run.strict).exit_code == 0

    @pytest.mark.parametrize("strict_first", [True, False])
    def test_any_playbook_can_fail_the_call(
        self, run: _Run, path: str, strict_first: bool
    ) -> None:
        pair = [run.strict, run.lax] if strict_first else [run.lax, run.strict]
        result = run.by(path, "-p", pair[0], "-p", pair[1], "--fail")
        assert result.exit_code == 1, result.output

    def test_malformed_metadata_exits_3(self, run: _Run, path: str) -> None:
        result = run.by(
            path,
            *("-p", run.strict, "--fail"),
            *("--meta", "other=x", "--meta-schema", str(run.schema)),
        )
        assert result.exit_code == 3, result.output
        assert run.report["results"]["metadata"]["valid"] is False

    def test_same_verdict_as_a_fresh_analysis(self, run: _Run, path: str) -> None:
        args = ("-p", run.strict, "-p", run.lax, "--meta", "team=now")
        run.by(path, *args)
        judged = run.report
        assert run.by("fresh", *args).exit_code == 0
        fresh = run.report
        for report in (judged, fresh):
            del report["request"]["timestamp"]
        assert judged == fresh


def _as_version_7(path: Path) -> None:
    """Rewrite a report as regis wrote it when the top level copied a playbook."""
    report = json.loads(path.read_text(encoding="utf-8"))
    first = report["playbooks"][0]
    report |= {"schemaVersion": 7, "playbook": first, "tier": None, "badges": []}
    report |= {key: first[key] for key in ("rules", "rules_summary")}
    path.write_text(json.dumps(report), encoding="utf-8")


@pytest.mark.parametrize("args", [("--cache",), ("--rerun", "size", "--report")])
def test_a_version_7_report_can_still_be_judged(run: _Run, args) -> None:
    run.analyze("-p", run.lax)
    _as_version_7(run.out / "report.json")
    again = (*args, str(run.out)) if "--report" in args else args
    result = CliRunner().invoke(
        main,
        ["analyze", "nginx:latest", "-p", run.strict, *again]
        + ([] if "--report" in args else ["-D", str(run.out), "-o", "report.{format}"]),
    )
    assert result.exit_code == 0, result.output
    assert "analyzing again" not in result.output
    assert run.report["schemaVersion"] == 8
    assert [pb["playbook_name"] for pb in run.report["playbooks"]] == ["strict"]
    assert not {"playbook", "rules", "rules_summary", "tier", "badges"} & set(
        run.report
    )


def test_evaluate_gives_the_verdict_of_the_analysis(run: _Run, tmp_path: Path) -> None:
    run.by("fresh", "-p", run.strict)
    fresh = run.report
    run.by("fresh", "-p", run.lax)
    out = tmp_path / "again"
    result = CliRunner().invoke(
        main,
        ["evaluate", str(run.out / "report.json"), "-p", run.strict, "-D", str(out)],
    )
    assert result.exit_code == 0, result.output
    again = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert again["playbooks"] == fresh["playbooks"]


class TestCache:
    def test_reuses_the_analysis_only(self, run: _Run) -> None:
        run.by("fresh", "-p", run.lax, "--meta", "team=earlier")
        _Size.runs = 0
        assert run.analyze("--cache", "-p", run.strict).exit_code == 0
        assert _Size.runs == 0
        assert run.report["playbooks"][0]["playbook_name"] == "strict"
        assert "metadata" not in run.report

    def test_without_playbook_the_builtin_one_judges(self, run: _Run) -> None:
        result = run.by("cache")
        assert result.exit_code == 0, result.output
        assert run.report["playbooks"][0]["playbook_name"] != "lax"

    def test_metadata_left_out_of_the_selection_is_dropped(self, run: _Run) -> None:
        run.by("cache", "-a", "size")
        assert set(run.report["results"]) == {"size"}

    def test_a_named_analyzer_must_be_cached(self, run: _Run) -> None:
        run.analyze("-a", "metadata")
        result = run.analyze("--cache", "-a", "size")
        assert "lacks size: analyzing again." in result.output

    def test_other_analyzer_inputs_analyze_again(self, run: _Run) -> None:
        run.analyze("-p", run.lax)
        meta = ("--meta", "analyzers.endoflife.product=nodejs")
        result = run.analyze("--cache", "-p", run.lax, *meta)
        assert "its analyzers.* metadata differ: analyzing again." in result.output

    def test_an_unreadable_cache_is_a_miss(self, run: _Run) -> None:
        run.out.mkdir()
        (run.out / "report.json").write_text("{ not json", encoding="utf-8")
        assert run.analyze("--cache", "-p", run.lax).exit_code == 0
        assert run.report["playbooks"][0]["playbook_name"] == "lax"
