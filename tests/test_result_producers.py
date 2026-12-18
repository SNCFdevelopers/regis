"""What a report records about the origin of each analyzer result (issue #977)."""

from __future__ import annotations

import json
import subprocess
from importlib import resources
from typing import Any
from unittest.mock import patch

import jsonschema
import pytest

from regis.adapters.driven.tools.caching_tool_runner import CachingToolRunner
from regis.adapters.driven.tools.subprocess_tool_runner import SubprocessToolRunner
from regis.core.application.analyze_image import AnalyzeImage
from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.analyzers.cve import CveAnalyzer
from regis.core.domain.analyzers.discovery import discover_analyzers
from regis.core.model.image_reference import ImageReference
from regis.core.model.report import REPORT_SCHEMA_VERSION
from tests.fakes import (
    FakeImageInspector,
    FakePresentationRenderer,
    FakeReportSink,
    FakeToolRunner,
)

IMAGE = ImageReference(registry="r.test", repository="lib/app", tag="1.0")
_RUNNER = "regis.adapters.driven.tools.subprocess_tool_runner"


class _VersionedTools(FakeToolRunner):
    def __init__(self, versions: dict[str, Any]) -> None:
        super().__init__()
        self._versions = versions

    def tool_version(self, tool: str) -> Any:
        return self._versions.get(tool)


def _use_case(tools: FakeToolRunner | None = None) -> AnalyzeImage:
    return AnalyzeImage(
        tools=tools or FakeToolRunner(),
        inspector_factory=lambda image: FakeImageInspector(),
        sink=FakeReportSink(),
        presentation=FakePresentationRenderer(),
    )


def _analyzer(name: str, result: dict | None = None, **declared: Any) -> type:
    class _Analyzer(BaseAnalyzer):
        def analyze(self, ctx: Any) -> dict:
            if result is None:
                raise TimeoutError("scan timed out")
            return {"analyzer": name, **result}

        def validate(self, report: dict) -> None:
            pass

    _Analyzer.name = name
    for key, value in declared.items():
        setattr(_Analyzer, key, value)
    return _Analyzer


# --- what each shipped analyzer declares -----------------------------------

_EXPECTED = {
    "cve": ("grype", "database"),
    "sbom": ("syft", "image"),
    "secrets": ("trufflehog", "time"),
    "dockle": ("dockle", "image"),
    "hadolint": ("hadolint", "image"),
    "size": ("", "image"),
    "provenance": ("cosign", "time"),
    "oci": ("", "time"),
    "versioning": ("", "time"),
    "freshness": ("", "time"),
    "popularity": ("", "time"),
    "scorecarddev": ("", "time"),
    "endoflife": ("", "time"),
    "document": ("", "time"),
    "metadata": ("", "call"),
}


def test_every_shipped_analyzer_is_listed() -> None:
    """A new analyzer must state here what its result depends on."""
    assert set(discover_analyzers()) == set(_EXPECTED)


@pytest.mark.parametrize("name", sorted(_EXPECTED))
def test_shipped_analyzer_declaration(name: str) -> None:
    cls = discover_analyzers()[name]
    assert (cls.tool, cls.depends_on) == _EXPECTED[name]


def test_declared_tools_are_in_the_manifest() -> None:
    from regis.adapters.driven.tools.manifest import load_manifest

    tools = {cls.tool for cls in discover_analyzers().values() if cls.tool}
    assert tools <= set(load_manifest())


# --- the producers entry ----------------------------------------------------


def test_entry_names_tool_version_and_dependency() -> None:
    uc = _use_case(_VersionedTools({"syft": "1.44.0"}))
    cls = _analyzer("sbom", {}, tool="syft", depends_on="image")
    assert uc.producer_of(cls, {}) == {
        "depends_on": "image",
        "tool": "syft",
        "tool_version": "1.44.0",
    }


def test_analyzer_that_declares_nothing_depends_on_time() -> None:
    assert _use_case().producer_of(_analyzer("plugin", {}), {}) == {
        "depends_on": "time"
    }


@pytest.mark.parametrize("declared", ["forever", "", None, 3])
def test_unknown_dependency_falls_back_to_time(declared: Any) -> None:
    cls = _analyzer("plugin", {}, depends_on=declared)
    assert _use_case().producer_of(cls, {})["depends_on"] == "time"


@pytest.mark.parametrize("version", [None, "", 3])
def test_unreadable_version_is_left_out(version: Any) -> None:
    uc = _use_case(_VersionedTools({"dockle": version}))
    cls = _analyzer("dockle", {}, tool="dockle", depends_on="image")
    assert uc.producer_of(cls, {}) == {"depends_on": "image", "tool": "dockle"}


def test_cve_entry_names_its_database() -> None:
    report = {
        "source": {
            "fetched_at": "2026-12-18T00:00:00+00:00",
            "built_at": "2026-12-17T08:00:00Z",
            "version": "v6.1.4",
            "checksum": "sha256:abc",
        }
    }
    entry = _use_case(_VersionedTools({"grype": "0.112.0"})).producer_of(
        CveAnalyzer, report
    )
    assert entry == {
        "depends_on": "database",
        "tool": "grype",
        "tool_version": "0.112.0",
        "database": {
            "built_at": "2026-12-17T08:00:00Z",
            "version": "v6.1.4",
            "checksum": "sha256:abc",
        },
    }


def test_cve_entry_without_database_details() -> None:
    assert "database" not in _use_case().producer_of(CveAnalyzer, {"source": {}})
    assert "database" not in _use_case().producer_of(CveAnalyzer, {})


def test_a_failing_database_reader_does_not_fail_the_entry() -> None:
    def _boom(report: dict) -> dict:
        raise RuntimeError("plugin bug")

    cls = _analyzer("plugin", {}, depends_on="database", database_of=_boom)
    assert _use_case().producer_of(cls, {}) == {"depends_on": "database"}


def test_a_database_reader_that_returns_no_mapping_is_ignored() -> None:
    cls = _analyzer("plugin", {}, database_of=lambda report: "yesterday")
    assert _use_case().producer_of(cls, {}) == {"depends_on": "time"}


# --- the report --------------------------------------------------------------


def _run(selected: dict[str, type], tools: FakeToolRunner | None = None) -> dict:
    uc = _use_case(tools)
    with patch(
        "regis.core.application.analyze_image.run_playbooks",
        lambda paths, report, **kwargs: dict(report),
    ):
        return uc.run_and_evaluate(
            IMAGE, selected, url="app:1.0", digest="sha256:d", formats=["json"]
        ).report


def test_report_holds_one_entry_per_result() -> None:
    report = _run(
        {
            "sbom": _analyzer("sbom", {}, tool="syft", depends_on="image"),
            "freshness": _analyzer("freshness", {}),
        },
        _VersionedTools({"syft": "1.44.0"}),
    )
    assert report["schemaVersion"] == REPORT_SCHEMA_VERSION == 7
    assert report["producers"] == {
        "freshness": {"depends_on": "time"},
        "sbom": {"depends_on": "image", "tool": "syft", "tool_version": "1.44.0"},
    }


def test_failed_analyzer_keeps_its_entry() -> None:
    report = _run(
        {
            "sbom": _analyzer("sbom", None, tool="syft", depends_on="image"),
            "ok": _analyzer("ok", {}),
        }
    )
    assert "error" in report["results"]["sbom"]
    assert report["producers"]["sbom"] == {"depends_on": "image", "tool": "syft"}


def _report_schema_validator() -> Any:
    from referencing import Registry, Resource

    root = resources.files("regis.schemas")
    schema = json.loads((root / "report" / "report.schema.json").read_text("utf-8"))
    registry: Any = Registry()
    for folder in ("playbook", "report"):
        for item in (root / folder).iterdir():
            if item.name.endswith(".json"):
                data = json.loads(item.read_text("utf-8"))
                resource = Resource.from_contents(data)
                registry = registry.with_resource(uri=item.name, resource=resource)
                if "$id" in data:
                    registry = registry.with_resource(
                        uri=data["$id"], resource=resource
                    )
    return jsonschema.validators.validator_for(schema)(schema, registry=registry)


_MINIMAL = {
    "schemaVersion": 7,
    "version": "0.0.0",
    "request": {
        "url": "app:1.0",
        "registry": "r.test",
        "repository": "lib/app",
        "tag": "1.0",
        "analyzers": ["sbom"],
        "timestamp": "2026-12-18T00:00:00+00:00",
    },
    "results": {"sbom": {"analyzer": "sbom"}},
}


def test_schema_accepts_a_report_with_and_without_producers() -> None:
    validator = _report_schema_validator()
    validator.validate(_MINIMAL)
    validator.validate(
        {
            **_MINIMAL,
            "producers": {
                "sbom": {"depends_on": "image", "tool": "syft", "tool_version": "1.0.0"}
            },
        }
    )


@pytest.mark.parametrize(
    "entry",
    [{}, {"depends_on": "forever"}, {"depends_on": "image", "extra": 1}],
)
def test_schema_refuses_a_malformed_entry(entry: dict) -> None:
    with pytest.raises(jsonschema.ValidationError):
        _report_schema_validator().validate({**_MINIMAL, "producers": {"sbom": entry}})


# --- reading the version from the binary -----------------------------------


def _completed(stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess([], 0, stdout=stdout, stderr=stderr)


@pytest.mark.parametrize(
    ("tool", "stdout", "stderr", "expected"),
    [
        ("grype", "grype 0.112.0\n", "", "0.112.0"),
        ("hadolint", "Haskell Dockerfile Linter 2.12.0\n", "", "2.12.0"),
        ("trufflehog", "", "trufflehog 3.95.3\n", "3.95.3"),
        ("dockle", "dockle version 0.4.15\n", "", "0.4.15"),
        ("cosign", "GitVersion:    v3.1.3\nGoVersion: go1.25.0\n", "", "3.1.3"),
        ("syft", "syft 1.44.0-rc.1+build\n", "", "1.44.0-rc.1+build"),
        ("grype", "no version here\n", "", None),
    ],
)
def test_version_is_read_from_the_binary(
    tool: str, stdout: str, stderr: str, expected: str | None
) -> None:
    with (
        patch(f"{_RUNNER}.find_tool", return_value=f"/bin/{tool}"),
        patch(
            f"{_RUNNER}.subprocess.run", return_value=_completed(stdout, stderr)
        ) as run,
    ):
        assert SubprocessToolRunner().tool_version(tool) == expected
    wanted = ["version"] if tool == "cosign" else ["--version"]
    assert run.call_args.args[0] == [f"/bin/{tool}", *wanted]


def test_version_is_asked_once_per_runner() -> None:
    runner = SubprocessToolRunner()
    with (
        patch(f"{_RUNNER}.find_tool", return_value="/bin/syft"),
        patch(
            f"{_RUNNER}.subprocess.run", return_value=_completed("syft 1.0.0")
        ) as run,
    ):
        assert runner.tool_version("syft") == runner.tool_version("syft") == "1.0.0"
    assert run.call_count == 1


def test_missing_tool_has_no_version_and_is_not_fetched() -> None:
    with (
        patch(f"{_RUNNER}.find_tool", return_value=None),
        patch(f"{_RUNNER}.ensure_tool") as ensure,
        patch(f"{_RUNNER}.subprocess.run") as run,
    ):
        assert SubprocessToolRunner().tool_version("syft") is None
    ensure.assert_not_called()
    run.assert_not_called()


@pytest.mark.parametrize(
    "failure", [subprocess.TimeoutExpired("syft", 10), OSError("not executable")]
)
def test_failing_version_command_gives_no_version(failure: Exception) -> None:
    with (
        patch(f"{_RUNNER}.find_tool", return_value="/bin/syft"),
        patch(f"{_RUNNER}.subprocess.run", side_effect=failure),
    ):
        assert SubprocessToolRunner().tool_version("syft") is None


def test_caching_runner_delegates_the_version() -> None:
    delegate = SubprocessToolRunner()
    with patch.object(delegate, "tool_version", return_value="1.2.3"):
        assert CachingToolRunner(delegate, share=False).tool_version("syft") == "1.2.3"


def test_port_default_knows_no_version() -> None:
    assert FakeToolRunner().tool_version("syft") is None


# --- finding a tool without fetching it ------------------------------------


def test_find_tool_prefers_the_path() -> None:
    from regis.adapters.driven.tools import resolver as process

    with patch.object(process.shutil, "which", return_value="/usr/bin/syft"):
        assert process.find_tool("syft") == "/usr/bin/syft"


def test_find_tool_uses_a_fetched_copy_and_never_downloads(tmp_path) -> None:
    from regis.adapters.driven.tools.fetcher import ToolFetcher
    from regis.adapters.driven.tools import resolver as process

    fetcher = ToolFetcher(cache_dir=tmp_path)
    with (
        patch.object(process.shutil, "which", return_value=None),
        patch.object(process, "_default_fetcher", return_value=fetcher),
        patch.object(fetcher, "_download_and_install") as download,
    ):
        assert process.find_tool("syft") is None
        assert process.find_tool("not-a-tool") is None
        assert fetcher.cached_path("not-a-tool") is None
        installed = fetcher._path_for(fetcher._tools["syft"])
        installed.parent.mkdir(parents=True)
        installed.write_text("#!/bin/sh\n")
        assert process.find_tool("syft") == str(installed)
    download.assert_not_called()


# --- A tool is named only when it was called --------------------------------


class _IdleTools(_VersionedTools):
    def tool_invoked(self, tool: str) -> bool:
        return False


def test_a_tool_that_was_not_called_is_not_named() -> None:
    analyzer = _analyzer("provenance", {}, tool="cosign", depends_on="time")
    use_case = _use_case(_IdleTools({"cosign": "3.1.3"}))
    assert use_case.producer_of(analyzer, {}) == {"depends_on": "time"}


def test_port_default_says_the_tool_was_called() -> None:
    assert FakeToolRunner().tool_invoked("cosign") is True


def test_runner_remembers_a_call_even_when_it_fails() -> None:
    from regis.core.domain.errors import ToolError

    runner = SubprocessToolRunner()
    assert runner.tool_invoked("cosign") is False
    with patch(f"{_RUNNER}.ensure_tool", side_effect=ToolError("no cosign")):
        with pytest.raises(ToolError):
            runner.verify_signature(IMAGE, identity="a", issuer="b")
        with pytest.raises(ToolError):
            runner.lint_dockerfile("FROM scratch")
    assert runner.tool_invoked("cosign") is True
    assert runner.tool_invoked("hadolint") is True
    assert runner.tool_invoked("grype") is False
    assert CachingToolRunner(runner, share=False).tool_invoked("cosign") is True


def test_cve_hands_over_its_source_block() -> None:
    from regis.core.domain.analyzers.cve import CveAnalyzer

    source = {"built_at": "2026-12-17T08:00:00Z", "fetched_at": "x"}
    assert CveAnalyzer.database_of({"source": source}) == source
    assert CveAnalyzer.database_of({}) is None
