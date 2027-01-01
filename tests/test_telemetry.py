"""The spans of a run: their tree, their attributes, and what their status means."""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
import requests
import responses
from click.testing import CliRunner, Result
from opentelemetry import trace
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest,
)
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

from regis.adapters.driven import telemetry as export
from regis.adapters.driven.registry.caching_image_inspector import CachingImageInspector
from regis.adapters.driven.tools import regctl
from regis.adapters.driving.cli.cli import main
from regis.core.application.analyze_image import AnalyzeImage
from regis.core.domain import telemetry
from regis.core.domain.analyzers.base import BaseAnalyzer
from regis.core.domain.analyzers.endoflife import _fetch_cycles
from regis.core.domain.analyzers.freshness import FreshnessAnalyzer
from regis.core.domain.analyzers.oci import OciAnalyzer
from regis.core.domain.analyzers.popularity import PopularityAnalyzer
from regis.core.domain.analyzers.scorecarddev import (
    _fetch_scorecard,
    _source_repo_from_dockerhub,
)
from regis.core.domain.declarations import operator_declarations
from regis.core.domain.errors import NotFoundError, RegistryError, ToolError
from regis.core.domain.signatures import Candidate, verify
from regis.core.model.image_reference import ImageReference
from tests.fakes import FakeImageInspector, FakeToolRunner

_CLI = "regis.adapters.driving.cli.commands.analyze"
DIGEST = "sha256:" + "ab" * 32
TRACE = "0af7651916cd43dd8448eb211c80319c"
PARENT = "b7ad6b7169203331"
IMAGE = ImageReference(registry="reg.example", repository="ns/app", tag="1.0")


@pytest.fixture
def spans(monkeypatch: pytest.MonkeyPatch) -> InMemorySpanExporter:
    """Record the spans in memory; no global provider is left behind."""
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(trace, "get_tracer", provider.get_tracer)
    monkeypatch.delenv("TRACEPARENT", raising=False)
    return exporter


def _by_name(spans: InMemorySpanExporter) -> dict[str, ReadableSpan]:
    """Index the spans: an analyzer by its name, the analysis by the span's."""
    return {
        str((s.attributes or {}).get("regis.analyzer.name", s.name)): s
        for s in spans.get_finished_spans()
    }


class _Size(BaseAnalyzer):
    name = "size"

    def analyze(self, ctx: Any) -> dict:
        return {"analyzer": "size", "layer_count": 5}

    def validate(self, report: dict) -> None:
        pass


class _Broken(_Size):
    name = "broken"

    def analyze(self, ctx: Any) -> dict:
        raise ToolError("https://cdn.example/blob?token=s3cret timed out")


def _playbook(root: Path, registry: str) -> str:
    path = root / "playbook.yaml"
    path.write_text(
        "apiVersion: regis.io/v1alpha1\nkind: Playbook\n"
        "metadata:\n  name: domains\n  labels:\n"
        "    app.kubernetes.io/version: 1.0.0\n"
        "spec:\n  rules:\n    - provider: core\n"
        "      criterion: registry-domain-whitelist\n"
        "      slug: domains\n      level: critical\n"
        f"      options:\n        domains: [{registry}]\n"
        "  analyzers: [size]\n",
        encoding="utf-8",
    )
    return str(path)


def _analyze(
    root: Path, *args: str, analyzers: dict[str, type] | None = None, digest: Any = None
) -> Result:
    with (
        patch(f"{_CLI}._discover_analyzers", return_value=analyzers or {"size": _Size}),
        patch(f"{_CLI}.RegistryClient") as client,
    ):
        client.return_value.get_digest.side_effect = digest or [DIGEST]
        return CliRunner().invoke(
            main,
            ["analyze", "nginx:latest", "-D", str(root / "out")]
            + ["-o", "report.{format}", *args],
        )


class TestAnalysis:
    def test_refused_image_is_a_healthy_span(self, spans, tmp_path, monkeypatch):
        monkeypatch.setenv("TRACEPARENT", f"00-{TRACE}-{PARENT}-01")
        result = _analyze(tmp_path, "--fail", "-p", _playbook(tmp_path, "other.test"))

        assert result.exit_code == 1, result.output
        root, child = _by_name(spans)["regis analyze"], _by_name(spans)["size"]
        assert root.status.status_code is StatusCode.OK
        assert dict(root.attributes) == {
            "container.image.name": "docker.io/library/nginx",
            "oci.manifest.digest": DIGEST,
            "regis.outcome": "failed",
        }
        assert format(root.context.trace_id, "032x") == TRACE
        assert format(root.parent.span_id, "016x") == PARENT
        assert child.name == "regis analyzer"
        assert child.status.status_code is StatusCode.OK
        assert child.parent.span_id == root.context.span_id
        assert child.attributes["oci.manifest.digest"] == DIGEST

    def test_without_a_parent_the_analysis_starts_its_own_trace(self, spans, tmp_path):
        result = _analyze(tmp_path, "-p", _playbook(tmp_path, "registry-1.docker.io"))

        assert result.exit_code == 0, result.output
        root = _by_name(spans)["regis analyze"]
        assert root.parent is None
        assert root.attributes["regis.outcome"] == "passed"

    def test_failed_analyzer_is_an_error_that_quotes_no_message(self, spans, tmp_path):
        analyzers = {"size": _Size, "broken": _Broken}
        playbook = _playbook(tmp_path, "registry-1.docker.io")
        result = _analyze(
            tmp_path,
            *("-a", "size", "-a", "broken", "-p", playbook),
            analyzers=analyzers,
        )

        assert result.exit_code == 0, result.output
        named = _by_name(spans)
        assert named["size"].status.status_code is StatusCode.OK
        assert named["broken"].status.status_code is StatusCode.ERROR
        assert named["broken"].status.description == "tool: ToolError"
        assert named["broken"].attributes["error.type"] == "tool"
        assert named["regis analyze"].status.status_code is StatusCode.ERROR
        assert named["regis analyze"].status.description == "tool: broken"
        assert named["regis analyze"].attributes["regis.outcome"] == "passed"
        for span in named.values():
            assert "s3cret" not in span.to_json()

    def test_unreadable_digest_is_an_error(self, spans, tmp_path):
        _analyze(tmp_path, digest=RegistryError("connection refused"))

        root = _by_name(spans)["regis analyze"]
        assert root.status.description == "registry: RegistryError"
        assert "oci.manifest.digest" not in root.attributes

    def test_aborted_run_is_an_error(self, spans, tmp_path):
        result = _analyze(tmp_path, "-p", str(tmp_path / "missing.yaml"))

        assert result.exit_code == 1
        root = _by_name(spans)["regis analyze"]
        assert root.status.status_code is StatusCode.ERROR
        assert root.attributes["error.type"] == "playbook"

    def test_rerun_names_the_image_of_the_report(self, spans, tmp_path):
        playbook = _playbook(tmp_path, "registry-1.docker.io")
        assert _analyze(tmp_path, "-p", playbook).exit_code == 0
        spans.clear()
        args = ("--rerun", "size", "--report", str(tmp_path / "out"), "-p", playbook)
        with patch(f"{_CLI}._discover_analyzers", return_value={"size": _Size}):
            result = CliRunner().invoke(main, ["analyze", "nginx:latest", *args])

        assert result.exit_code == 0, result.output
        named = _by_name(spans)
        assert named["size"].parent.span_id == named["regis analyze"].context.span_id
        assert named["size"].attributes["oci.manifest.digest"] == DIGEST


@pytest.mark.parametrize(
    ("statuses", "outcome"),
    [
        (["passed", "incomplete", "failed"], "failed"),
        (["passed", "incomplete"], "incomplete"),
        (["passed", "error"], "incomplete"),
        (["passed"], "passed"),
    ],
)
def test_outcome(spans, statuses, outcome):
    report = {"playbooks": [{"rules": [{"status": s}]} for s in statuses]}
    with telemetry.analysis({}):
        telemetry.set_outcome(report)
    assert _by_name(spans)["regis analyze"].attributes["regis.outcome"] == outcome


def test_outside_an_analysis_nothing_is_recorded(spans):
    telemetry.set_outcome({})
    telemetry.set_image("reg.example", "ns/app")
    telemetry.report_error(ToolError("x"))
    assert spans.get_finished_spans() == ()


class _DownInspector(FakeImageInspector):
    """A registry that fails every read with the given error."""

    def __init__(self, error: Exception) -> None:
        super().__init__()
        self._error = error

    def _fail(self, *_: Any) -> Any:
        raise self._error

    list_tags = get_manifest = get_blob = get_digest = get_referrers = _fail


def _run(analyzer: type, inspector: FakeImageInspector, tools: Any = None) -> dict:
    use_case = AnalyzeImage(
        tools=tools or FakeToolRunner(),
        inspector_factory=lambda _: CachingImageInspector(inspector),
    )
    return use_case.run(IMAGE, {analyzer.name: analyzer})[analyzer.name]


class TestSwallowedFailures:
    """An analyzer that goes on without an answer still shows what failed."""

    def test_unreachable_registry(self, spans):
        report = _run(FreshnessAnalyzer, _DownInspector(RegistryError("refused")))

        assert "error" not in report
        span = _by_name(spans)["freshness"]
        assert span.status.status_code is StatusCode.ERROR
        assert span.attributes["error.type"] == "registry"

    def test_absent_tag_is_not_a_failure(self, spans):
        _run(FreshnessAnalyzer, _DownInspector(NotFoundError("no latest")))

        assert _by_name(spans)["freshness"].status.status_code is StatusCode.OK

    def test_failure_in_the_pool_of_the_oci_analyzer(self, spans):
        class _PlatformsDown(FakeImageInspector):
            def get_manifest(self, reference: str) -> dict[str, Any]:
                if reference != IMAGE.tag:
                    raise RegistryError("refused")
                return {
                    "mediaType": "application/vnd.oci.image.index.v1+json",
                    "manifests": [
                        {
                            "digest": DIGEST,
                            "platform": {"os": "linux", "architecture": "amd64"},
                        }
                    ],
                }

        _run(OciAnalyzer, _PlatformsDown())

        assert _by_name(spans)["oci"].attributes["error.type"] == "registry"

    def test_signature_tool_cannot_run(self, spans):
        def broken(*_: Any) -> Any:
            raise ToolError("cosign not found")

        candidates = [
            Candidate("legacy-tag", "a", ("me", "issuer")),
            Candidate("legacy-tag", "b", None),
        ]
        with telemetry.analyzer("provenance"):
            verify(candidates, broken, broken)

        assert _by_name(spans)["provenance"].status.description == "tool: ToolError"

    def test_declarations_tool_cannot_run(self, spans):
        class _NoCosign(FakeToolRunner):
            def verified_attestations(self, *_: Any) -> Any:
                raise ToolError("cosign not found")

        with telemetry.analyzer("endoflife"):
            operator_declarations(IMAGE, FakeImageInspector(digest=DIGEST), _NoCosign())

        assert _by_name(spans)["endoflife"].status.description == "tool: ToolError"

    @pytest.mark.parametrize(
        ("answer", "status"),
        [
            ({"status": 404}, StatusCode.OK),
            ({"status": 503}, StatusCode.ERROR),
            ({"body": requests.ConnectionError("refused")}, StatusCode.ERROR),
        ],
    )
    @pytest.mark.parametrize(
        "call",
        [
            lambda: _fetch_cycles("nginx"),
            lambda: _fetch_scorecard("github.com", "o", "r"),
            lambda: _source_repo_from_dockerhub("library/nginx"),
            lambda: _run(PopularityAnalyzer, FakeImageInspector()),
        ],
    )
    @responses.activate
    def test_http_service(self, spans, call, answer, status):
        responses.add(responses.GET, re.compile(".*"), **answer)
        with telemetry.analyzer("remote"):
            call()

        assert {s.status.status_code for s in spans.get_finished_spans()} == {status}


def test_regctl_tells_an_absent_reference_from_a_failure(monkeypatch):
    def answer(stderr: str) -> None:
        error = subprocess.CalledProcessError(1, ["regctl"], stderr=stderr)
        monkeypatch.setattr(regctl, "ensure_tool", lambda _: "regctl")
        monkeypatch.setattr(
            regctl.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(error)
        )
        regctl.run_regctl(regctl._RegctlCreds("reg.example", None, None), [])

    with pytest.raises(NotFoundError):
        answer("request failed: not found [http 404]: ")
    with pytest.raises(RegistryError) as caught:
        answer("dial tcp: connection refused")
    assert not isinstance(caught.value, NotFoundError)


# ----------------------------------------------------------------------
# Export
# ----------------------------------------------------------------------


@pytest.fixture
def collector() -> Iterator[tuple[str, list[ExportTraceServiceRequest]]]:
    """An OTLP/HTTP collector that keeps what it receives."""
    received: list[ExportTraceServiceRequest] = []

    class _Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers["Content-Length"]))
            received.append(ExportTraceServiceRequest.FromString(body))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *_: Any) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", received
    server.shutdown()
    server.server_close()


@pytest.fixture
def report_dir(tmp_path: Path) -> Path:
    """A report that ``--rerun metadata`` judges again, without any network."""
    assert _analyze(tmp_path, "-a", "size").exit_code == 0
    return tmp_path / "out"


def _regis(report_dir: Path, **environ: str) -> subprocess.CompletedProcess[str]:
    """Run the real command in a process of its own, as uske does."""
    clean = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("OTEL_", "TRACE"))
    }
    return subprocess.run(
        [sys.executable, "-m", "regis.adapters.driving.cli.cli", "analyze"]
        + ["--rerun", "metadata", "--report", str(report_dir)],
        capture_output=True,
        text=True,
        check=False,
        env={**clean, "NO_PROXY": "127.0.0.1", **environ},
    )


def test_spans_reach_the_collector(collector, report_dir):
    url, received = collector
    done = _regis(
        report_dir,
        OTEL_EXPORTER_OTLP_ENDPOINT=url,
        OTEL_RESOURCE_ATTRIBUTES="service.instance.id=bench",
        TRACEPARENT=f"00-{TRACE}-{PARENT}-01",
    )

    assert done.returncode == 0, done.stderr
    (resource_spans,) = received[0].resource_spans
    resource = {a.key: a.value.string_value for a in resource_spans.resource.attributes}
    assert resource["service.name"] == "regis"
    assert resource["service.version"]
    assert resource["service.instance.id"] == "bench"
    (span,) = resource_spans.scope_spans[0].spans
    assert (span.name, span.trace_id.hex()) == ("regis analyze", TRACE)


def test_silent_collector_delays_the_exit_by_a_bounded_time(report_dir):
    reference = _regis(report_dir)
    verdict = json.loads((report_dir / "report.json").read_text())["playbooks"]
    with socket.create_server(("127.0.0.1", 0)) as server:
        started = time.monotonic()
        url = f"http://127.0.0.1:{server.getsockname()[1]}"
        done = _regis(report_dir, OTEL_EXPORTER_OTLP_ENDPOINT=url)
        elapsed = time.monotonic() - started

    assert done.returncode == reference.returncode == 0
    assert done.stdout == reference.stdout
    assert "did not answer within 5s" in done.stderr
    assert elapsed < 15
    again = json.loads((report_dir / "report.json").read_text())["playbooks"]
    assert again == verdict


class TestActivation:
    @pytest.fixture(autouse=True)
    def _no_settings(self, monkeypatch: pytest.MonkeyPatch) -> None:
        for name in [n for n in os.environ if n.startswith("OTEL_")]:
            monkeypatch.delenv(name)

    @pytest.mark.parametrize(
        "settings",
        [
            {},
            {"OTEL_EXPORTER_OTLP_ENDPOINT": ""},
            {"OTEL_EXPORTER_OTLP_ENDPOINT": "http://c", "OTEL_SDK_DISABLED": "true"},
            {"OTEL_EXPORTER_OTLP_ENDPOINT": "http://c", "OTEL_TRACES_EXPORTER": "none"},
        ],
    )
    def test_stays_off(self, monkeypatch, caplog, settings):
        for name, value in settings.items():
            monkeypatch.setenv(name, value)
        assert export._provider() is None
        assert caplog.text == ""

    def test_instance_is_not_drawn_at_random(self, monkeypatch):
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", "http://c/v1/traces")
        provider = export._provider()
        assert provider is not None
        assert "service.instance.id" not in provider.resource.attributes
        assert provider.resource.attributes["telemetry.sdk.name"] == "opentelemetry"
        provider.shutdown()

    def test_other_protocol_says_why_nothing_is_exported(self, monkeypatch, caplog):
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://c:4317")
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_PROTOCOL", "grpc")
        assert export._provider() is None
        assert "not grpc" in caplog.text

    def test_missing_extra_says_how_to_install_it(self, monkeypatch, caplog):
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://c")
        name = "opentelemetry.exporter.otlp.proto.http.trace_exporter"
        monkeypatch.setitem(sys.modules, name, None)
        assert export._provider() is None
        assert "regis[otel]" in caplog.text

    def test_wrong_setting_never_stops_the_run(self, monkeypatch, caplog):
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://c")
        with patch(
            "opentelemetry.sdk.trace.export.BatchSpanProcessor",
            side_effect=ValueError("bad"),
        ):
            assert export._provider() is None
        assert "No trace exported: bad" in caplog.text

    def test_flushes_what_the_block_recorded(self, monkeypatch, collector):
        url, received = collector
        monkeypatch.setenv("NO_PROXY", "127.0.0.1")
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", url)
        provider: list[TracerProvider] = []
        monkeypatch.setattr(trace, "set_tracer_provider", provider.append)
        with export.exporting():
            provider[0].get_tracer("t").start_span("one").end()
        assert received[0].resource_spans[0].scope_spans[0].spans[0].name == "one"

    def test_late_flush_is_logged(self, monkeypatch, caplog):
        released = threading.Event()
        monkeypatch.setattr(export, "FLUSH_TIMEOUT", 0.01)
        monkeypatch.setattr(trace, "set_tracer_provider", lambda _: None)
        slow = type("P", (), {"shutdown": lambda _: released.wait(5)})()
        monkeypatch.setattr(export, "_provider", lambda: slow)
        with export.exporting():
            pass
        released.set()
        assert "not fully exported" in caplog.text
