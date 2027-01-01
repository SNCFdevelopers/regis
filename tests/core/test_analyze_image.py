"""Tests for the AnalyzeImage use-case (the analyzer loop)."""

from __future__ import annotations

import logging
import re

import pytest

from regis.core.application.analyze_image import (
    AnalyzeImage,
    AnalyzerOutcome,
)
from regis.core.domain.context import AnalysisContext
from regis.core.domain.errors import (
    AnalyzerError,
    RegistryError,
    ToolError,
)
from regis.core.model.image_reference import ImageReference
from tests.fakes import (
    FakeImageInspector,
    FakeToolRunner,
)

IMAGE = ImageReference(registry="reg.example", repository="ns/app", tag="1.0")


def _make_use_case(*, tools=None):
    """Build an AnalyzeImage with in-memory factories."""
    return AnalyzeImage(
        tools=tools or FakeToolRunner(),
        inspector_factory=lambda image: FakeImageInspector(),
    )


class _CtxAnalyzer:
    """Ctx-based analyzer; reads tools + image from the context."""

    name = "ctxone"

    def analyze(self, ctx: AnalysisContext) -> dict:
        assert isinstance(ctx, AnalysisContext)
        return {
            "analyzer": self.name,
            "repository": ctx.image.repository,
            "vulns": ctx.tools.scan_vulnerabilities(ctx.image).get("count", 0),
        }

    def validate(self, report: dict) -> None:
        pass


class _SimpleAnalyzer:
    """Minimal ctx-based analyzer returning a fixed report."""

    name = "simpleone"

    def analyze(self, ctx: AnalysisContext) -> dict:
        return {"analyzer": self.name, "repository": ctx.image.repository}

    def validate(self, report: dict) -> None:
        pass


def _raiser(name, exc):
    class _Boom:
        def analyze(self, ctx):
            raise exc

        def validate(self, report):
            pass

    _Boom.name = name
    return _Boom


def test_dispatch_context_branch_uses_tools_and_image():
    uc = _make_use_case(tools=FakeToolRunner(scan_vulnerabilities={"count": 7}))
    reports = uc.run(IMAGE, {"ctxone": _CtxAnalyzer})
    assert reports["ctxone"] == {
        "analyzer": "ctxone",
        "repository": "ns/app",
        "vulns": 7,
    }


def test_run_collects_multiple_and_keys_by_selected_name():
    uc = _make_use_case(tools=FakeToolRunner(scan_vulnerabilities={"count": 1}))
    reports = uc.run(IMAGE, {"a": _CtxAnalyzer, "b": _SimpleAnalyzer})
    assert set(reports) == {"a", "b"}


def test_validate_is_called_and_failure_is_captured():
    class _BadValidate:
        name = "bad"

        def analyze(self, ctx):
            return {"x": 1}

        def validate(self, report):
            raise AnalyzerError("schema nope")

    uc = _make_use_case()
    reports = uc.run(IMAGE, {"bad": _BadValidate})
    assert reports["bad"] == {
        "analyzer": "bad",
        "error": {"type": "analysis", "message": "schema nope"},
    }


@pytest.mark.parametrize(
    ("exc", "etype"),
    [
        (RegistryError("reg down"), "registry"),
        (AnalyzerError("bad data"), "analysis"),
        (ToolError("grype missing"), "tool"),
        (RuntimeError("???"), "unexpected"),
    ],
)
def test_errors_are_classified_into_stubs(exc, etype):
    uc = _make_use_case()
    reports = uc.run(IMAGE, {"boom": _raiser("boom", exc)})
    assert reports["boom"]["analyzer"] == "boom"
    assert reports["boom"]["error"]["type"] == etype
    assert reports["boom"]["error"]["message"] == str(exc)


def test_failing_analyzer_does_not_abort_others():
    uc = _make_use_case()
    selected = {"ok": _SimpleAnalyzer, "boom": _raiser("boom", ToolError("x"))}
    reports = uc.run(IMAGE, selected)
    assert reports["ok"]["analyzer"] == "simpleone"
    assert reports["boom"]["error"]["type"] == "tool"


def test_on_progress_receives_one_outcome_per_analyzer():
    uc = _make_use_case()
    seen: list[AnalyzerOutcome] = []
    selected = {"ok": _SimpleAnalyzer, "boom": _raiser("boom", ToolError("x"))}
    uc.run(IMAGE, selected, on_progress=seen.append)
    by_name = {o.name: o for o in seen}
    assert set(by_name) == {"ok", "boom"}
    assert by_name["ok"].error_type is None
    assert by_name["boom"].error_type == "tool"
    assert by_name["boom"].error_message == "x"
    assert all(o.elapsed >= 0.0 for o in seen)


def test_run_one_returns_report_and_reraises():
    uc = _make_use_case(tools=FakeToolRunner(scan_vulnerabilities={"count": 3}))
    assert uc.run_one(IMAGE, _CtxAnalyzer)["vulns"] == 3
    with pytest.raises(ToolError, match="x"):
        uc.run_one(IMAGE, _raiser("boom", ToolError("x")))


def test_run_one_logs_debug_timing(caplog):
    uc = _make_use_case()
    with caplog.at_level(logging.DEBUG, logger="regis.core.application.analyze_image"):
        uc.run_one(IMAGE, _SimpleAnalyzer)
    recs = [
        r
        for r in caplog.records
        if "simpleone" in r.getMessage() and "finished in" in r.getMessage()
    ]
    assert len(recs) == 1
    assert recs[0].levelno == logging.DEBUG
    assert re.search(r"finished in \d+\.\d{2}s", recs[0].getMessage())


def test_run_logs_timing_even_on_failure(caplog):
    uc = _make_use_case()
    with caplog.at_level(logging.DEBUG, logger="regis.core.application.analyze_image"):
        uc.run(IMAGE, {"boom": _raiser("boom", AnalyzerError("kaboom"))})
    recs = [
        r
        for r in caplog.records
        if "boom" in r.getMessage() and "finished in" in r.getMessage()
    ]
    assert len(recs) == 1


def test_run_caps_workers_at_selection_size_and_runs_serially():
    # max_workers larger than selection must still succeed (no crash, all run).
    uc = _make_use_case()
    reports = uc.run(IMAGE, {"a": _SimpleAnalyzer}, max_workers=10)
    assert set(reports) == {"a"}
    reports = uc.run(IMAGE, {"a": _SimpleAnalyzer}, max_workers=1)
    assert set(reports) == {"a"}
    reports = uc.run(IMAGE, {"a": _SimpleAnalyzer}, max_workers=0)
    assert set(reports) == {"a"}


def test_run_empty_selection_returns_empty():
    uc = _make_use_case()
    assert uc.run(IMAGE, {}) == {}


# ---------------------------------------------------------------------------
# analyze(): the report of a run, before any playbook judges it
# ---------------------------------------------------------------------------


class _SimpleCtxAnalyzer:
    """Minimal ctx-based analyzer for analyze tests."""

    name = "a"

    def analyze(self, ctx: AnalysisContext) -> dict:
        return {"analyzer": self.name, "ok": True}

    def validate(self, report: dict) -> None:
        pass


def _analyze(selected, **kwargs):
    return _make_use_case().analyze(
        IMAGE, selected, url="nginx:latest", digest="sha256:d", **kwargs
    )


def test_analyze_assembles_the_report():
    report = _analyze({"a": _SimpleCtxAnalyzer})
    assert report["results"]["a"] == {"analyzer": "a", "ok": True}
    assert report["schemaVersion"] is not None
    request = dict(report["request"])
    assert request.pop("timestamp")
    assert request == {
        "url": "nginx:latest",
        "digest": "sha256:d",
        "registry": IMAGE.registry,
        "repository": IMAGE.repository,
        "tag": IMAGE.tag,
        "analyzers": ["a"],
    }


def test_analyze_does_not_judge():
    report = _analyze({"a": _SimpleCtxAnalyzer})
    assert {"playbooks", "playbook", "rules", "tier"}.isdisjoint(report)


def test_analyze_keeps_the_metadata():
    report = _analyze({"a": _SimpleCtxAnalyzer}, metadata={"ci": {"x": "1"}})
    assert report["metadata"] == {"ci": {"x": "1"}}


def test_analyze_without_metadata_has_no_metadata_key():
    assert "metadata" not in _analyze({"a": _SimpleCtxAnalyzer})


def test_analyze_empty_selection_raises():
    with pytest.raises(AnalyzerError):
        _analyze({})


def test_run_builds_one_inspector_for_the_whole_run():
    # The inspector_factory must be called once per run (shared across analyzers),
    # not once per analyzer in _dispatch.
    builds: list[ImageReference] = []

    def counting_factory(image: ImageReference) -> FakeImageInspector:
        builds.append(image)
        return FakeImageInspector()

    use_case = AnalyzeImage(
        tools=FakeToolRunner(),
        inspector_factory=counting_factory,
    )
    reports = use_case.run(
        IMAGE, {"a": _SimpleAnalyzer, "b": _SimpleAnalyzer, "c": _SimpleAnalyzer}
    )
    assert set(reports) == {"a", "b", "c"}
    assert len(builds) == 1  # one inspector for three analyzers


def test_run_one_builds_a_single_inspector():
    builds: list[ImageReference] = []

    def counting_factory(image: ImageReference) -> FakeImageInspector:
        builds.append(image)
        return FakeImageInspector()

    use_case = AnalyzeImage(
        tools=FakeToolRunner(),
        inspector_factory=counting_factory,
    )
    report = use_case.run_one(IMAGE, _SimpleAnalyzer)
    assert report["analyzer"] == "simpleone"
    assert len(builds) == 1


# ---------------------------------------------------------------------------
# tools_decorator injection tests
# ---------------------------------------------------------------------------


class _RecordingDecorator:
    """Wraps a ToolRunner, records (base, share) and whether close() ran."""

    instances: list = []

    def __init__(self, base, share):
        self.base = base
        self.share = share
        self.closed = False
        _RecordingDecorator.instances.append(self)

    def __getattr__(self, name):
        return getattr(self.base, name)

    def close(self):
        self.closed = True


def _make_with_decorator():
    _RecordingDecorator.instances = []
    uc = AnalyzeImage(
        tools=FakeToolRunner(),
        tools_decorator=lambda base, share: _RecordingDecorator(base, share),
        inspector_factory=lambda image: FakeImageInspector(),
    )
    return uc


def test_run_applies_decorator_with_share_true_when_cve_and_sbom_selected():
    uc = _make_with_decorator()
    uc.run(IMAGE, {"cve": _SimpleAnalyzer, "sbom": _SimpleAnalyzer})
    assert len(_RecordingDecorator.instances) == 1
    deco = _RecordingDecorator.instances[0]
    assert deco.share is True
    assert deco.closed is True  # run() closed it in finally


def test_run_closes_decorator_even_when_an_analyzer_raises():
    # The finally block is the tempdir-cleanup safety net; prove it fires when
    # an analyzer errors (the run still completes — failures are stubbed).
    uc = _make_with_decorator()
    uc.run(IMAGE, {"cve": _SimpleAnalyzer, "sbom": _raiser("sbom", ToolError("x"))})
    assert _RecordingDecorator.instances[0].closed is True


def test_run_share_false_when_only_one_image_tool_selected():
    uc = _make_with_decorator()
    uc.run(IMAGE, {"cve": _SimpleAnalyzer, "other": _SimpleAnalyzer})
    assert _RecordingDecorator.instances[0].share is False


def test_run_one_does_not_apply_the_decorator():
    uc = _make_with_decorator()
    uc.run_one(IMAGE, _SimpleAnalyzer)
    assert _RecordingDecorator.instances == []  # passthrough on the single path


def test_no_decorator_uses_tools_directly():
    uc = _make_use_case(tools=FakeToolRunner(scan_vulnerabilities={"count": 9}))
    reports = uc.run(IMAGE, {"ctxone": _CtxAnalyzer})
    assert reports["ctxone"]["vulns"] == 9


# ----------------------------------------------------------------------
# Metadata validation on the normal path
# ----------------------------------------------------------------------


def _required_schema(tmp_path, field):
    import json

    path = tmp_path / "meta.schema.json"
    path.write_text(
        json.dumps(
            {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "type": "object",
                "required": [field],
                "properties": {field: {"type": "string"}},
            }
        ),
        encoding="utf-8",
    )
    return path


def test_analyze_metadata_analyzer_sees_supplied_metadata(monkeypatch):
    """The metadata analyzer validates the --meta values, not an empty dict."""
    from regis.core.domain.analyzers.metadata import MetadataAnalyzer

    uc = _make_use_case()

    result = uc.analyze(
        IMAGE,
        {"a": _SimpleCtxAnalyzer, "metadata": MetadataAnalyzer},
        url="nginx:latest",
        digest="sha256:d",
        metadata={"PROJECT_ID": "PROJ-42"},
    )
    meta = result["results"]["metadata"]
    assert meta["metadata"] == {"PROJECT_ID": "PROJ-42"}
    assert "metadata" in result["request"]["analyzers"]


def test_analyze_missing_required_metadata_is_invalid(tmp_path):
    """The false green: a declared-but-missing field must not report valid."""
    from regis.core.domain.analyzers.metadata import MetadataAnalyzer

    schema = _required_schema(tmp_path, "SAISINE_URL")
    uc = _make_use_case()

    result = uc.analyze(
        IMAGE,
        {"a": _SimpleCtxAnalyzer, "metadata": MetadataAnalyzer},
        url="nginx:latest",
        digest="sha256:d",
        metadata={"PROJECT_ID": "PROJ-42"},
        meta_schema_paths=[schema],
    )
    meta = result["results"]["metadata"]
    assert meta["valid"] is False
    assert meta["metadata_validation"]["SAISINE_URL"]["valid"] is False
    assert meta["schema_sources"] == [str(schema)]


def test_analyze_unreadable_schema_aborts(tmp_path):
    """A broken regime is not an absent regime: the run fails instead of degrading."""
    from regis.core.domain.analyzers.metadata import MetadataAnalyzer

    broken = tmp_path / "meta.schema.json"
    broken.write_text("{ not json", encoding="utf-8")
    uc = _make_use_case()

    with pytest.raises(AnalyzerError, match="meta.schema.json"):
        uc.analyze(
            IMAGE,
            {"a": _SimpleCtxAnalyzer, "metadata": MetadataAnalyzer},
            url="nginx:latest",
            digest="sha256:d",
            metadata={"PROJECT_ID": "PROJ-42"},
            meta_schema_paths=[broken],
        )


def test_analyze_metadata_only_selection(monkeypatch):
    """`-a metadata` alone must still produce a report."""
    from regis.core.domain.analyzers.metadata import MetadataAnalyzer

    uc = _make_use_case()

    result = uc.analyze(
        IMAGE,
        {"metadata": MetadataAnalyzer},
        url="nginx:latest",
        digest="sha256:d",
        metadata={"PROJECT_ID": "PROJ-42"},
    )
    assert result["results"]["metadata"]["valid"] is True


def test_analyze_forwards_advisory(tmp_path):
    """Advisory travels to the analyzer so the emitted report carries the advisory mode."""
    from regis.core.domain.analyzers.metadata import MetadataAnalyzer

    schema = _required_schema(tmp_path, "SAISINE_URL")
    uc = _make_use_case()

    result = uc.analyze(
        IMAGE,
        {"a": _SimpleCtxAnalyzer, "metadata": MetadataAnalyzer},
        url="nginx:latest",
        digest="sha256:d",
        metadata={"PROJECT_ID": "PROJ-42"},
        meta_schema_paths=[schema],
        meta_advisory=True,
    )
    meta = result["results"]["metadata"]
    assert meta["enforcement"] == "advisory"
    assert meta["valid"] is False


def test_analyze_document_runs_only_with_sources(monkeypatch):
    """Without --source the document analyzer is left out; a failing source is a stub."""
    from regis.core.domain.analyzers.document import DocumentAnalyzer

    selected = {"a": _SimpleCtxAnalyzer, "document": DocumentAnalyzer}
    assert "document" not in _analyze(selected)["results"]

    sources = {"s": {"url": "https://${metadata.host}/x", "facts": {"f": "f"}}}
    report = _analyze(selected, sources=sources)
    assert report["results"]["document"]["error"]["type"] == "analysis"


class _MetaAnalyzer:
    """Reports what it reads from analyzers.metaone."""

    name = "metaone"

    def analyze(self, ctx: AnalysisContext) -> dict:
        return {"analyzer": self.name, "inputs": dict(ctx.inputs(self.name))}

    def validate(self, report: dict) -> None:
        pass


def test_run_and_run_one_hand_the_metadata_to_analyzers():
    uc = _make_use_case()
    meta = {"analyzers": {"metaone": {"product": "nodejs"}}}
    reports = uc.run(IMAGE, {"metaone": _MetaAnalyzer}, metadata=meta)
    assert reports["metaone"]["inputs"] == {"product": "nodejs"}
    assert uc.run_one(IMAGE, _MetaAnalyzer, meta)["inputs"] == {"product": "nodejs"}
    assert uc.run_one(IMAGE, _MetaAnalyzer)["inputs"] == {}
