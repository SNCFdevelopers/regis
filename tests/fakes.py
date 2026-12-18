"""In-memory fakes implementing the hexagonal ports, for hermetic tests."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from regis.core.domain.context import AnalysisContext
from regis.core.model.image_reference import ImageReference
from regis.core.model.report import Report
from regis.core.ports.analyzer_provider import AnalyzerProvider
from regis.core.ports.image_inspector import ImageInspector
from regis.core.ports.presentation_renderer import PresentationRenderer
from regis.core.ports.report_sink import ReportSink
from regis.core.ports.tool_runner import ToolResult, ToolRunner


class FakeImageInspector(ImageInspector):
    """Returns canned registry data; no network.

    ``get_manifest``/``get_blob`` consult the optional per-reference ``manifests``/
    ``blobs`` maps first (keyed by reference/digest), falling back to the single
    canned ``manifest``/``blob`` value when a key is absent — so a multi-arch path
    can return distinct manifests/configs per reference.
    """

    def __init__(
        self,
        *,
        tags: list[str] | None = None,
        manifest: dict[str, Any] | None = None,
        blob: dict[str, Any] | None = None,
        digest: str | None = "sha256:fake",
        manifests: Mapping[str, dict[str, Any]] | None = None,
        blobs: Mapping[str, dict[str, Any]] | None = None,
        referrers: Mapping[str, list[dict[str, Any]]] | None = None,
    ) -> None:
        self._tags = tags or []
        self._manifest = manifest or {}
        self._blob = blob or {}
        self._digest = digest
        self._manifests: dict[str, dict[str, Any]] = dict(manifests or {})
        self._blobs: dict[str, dict[str, Any]] = dict(blobs or {})
        self._referrers: dict[str, list[dict[str, Any]]] = dict(referrers or {})

    def list_tags(self) -> list[str]:
        return list(self._tags)

    def get_manifest(self, reference: str) -> dict[str, Any]:
        return dict(self._manifests.get(reference, self._manifest))

    def get_blob(self, digest: str) -> dict[str, Any]:
        return dict(self._blobs.get(digest, self._blob))

    def get_digest(self, reference: str) -> str | None:
        return self._digest

    def get_referrers(self, digest: str) -> list[dict[str, Any]]:
        return list(self._referrers.get(digest, []))


class FakeToolRunner(ToolRunner):
    """Returns canned tool output per capability; no subprocess."""

    def __init__(self, **canned: Any) -> None:
        self._canned = canned

    def scan_vulnerabilities(self, image: ImageReference) -> dict[str, Any]:
        return self._canned.get("scan_vulnerabilities", {})

    def generate_sbom(self, image: ImageReference) -> dict[str, Any]:
        return self._canned.get("generate_sbom", {})

    def scan_secrets(self, image: ImageReference) -> list[dict[str, Any]]:
        return self._canned.get("scan_secrets", [])

    def lint_dockerfile(self, dockerfile: str) -> list[dict[str, Any]]:
        return self._canned.get("lint_dockerfile", [])

    def audit_image(self, image: ImageReference) -> dict[str, Any]:
        return self._canned.get("audit_image", {})

    def verify_signature(
        self, image: ImageReference, *, identity: str, issuer: str
    ) -> bool:
        # Canned as the set of (identity, issuer) pairs that verify.
        return (identity, issuer) in self._canned.get("verify_signature", set())

    def verified_attestations(
        self, image: ImageReference, predicate_type: str
    ) -> tuple[list[dict[str, Any]], list[str]]:
        # Canned as the statements that verify, or an exception to raise.
        canned = self._canned.get("verified_attestations", [])
        if isinstance(canned, Exception):
            raise canned
        return list(canned), list(self._canned.get("attestation_gaps", []))

    def run(
        self, tool: str, args: Sequence[str], *, timeout: int | None = None
    ) -> ToolResult:
        # Always a zero-exit empty result; subclass if a test needs a failure path.
        return ToolResult(stdout="", stderr="", exit_code=0)


class FakeReportSink(ReportSink):
    """Records emissions in memory; writes nothing to disk."""

    def __init__(self) -> None:
        self.emitted: list[tuple[Report, tuple[str, ...]]] = []

    def emit(self, report: Report, *, formats: Sequence[str]) -> list[Path]:
        self.emitted.append((report, tuple(formats)))
        return [Path(f"report.{fmt}") for fmt in formats]


class FakePresentationRenderer(PresentationRenderer):
    """Records render calls in memory; renders nothing."""

    def __init__(self) -> None:
        self.rendered: list[Report] = []

    def render(self, report: Report) -> None:
        self.rendered.append(report)


class StubAnalyzerProvider(AnalyzerProvider):
    """Returns a fixed analyzer mapping; no entry-point discovery."""

    def __init__(self, analyzers: Mapping[str, type]) -> None:
        self._analyzers = dict(analyzers)

    def available(self) -> Mapping[str, type]:
        return dict(self._analyzers)


def make_ctx(
    *,
    inspector: ImageInspector | None = None,
    tools: ToolRunner | None = None,
    registry: str = "docker.io",
    repository: str = "library/nginx",
    tag: str = "1.0",
    platform: str | None = None,
) -> AnalysisContext:
    """Build an AnalysisContext with fake ports for analyzer tests."""
    return AnalysisContext(
        image=ImageReference(
            registry=registry, repository=repository, tag=tag, platform=platform
        ),
        inspector=inspector if inspector is not None else FakeImageInspector(),
        tools=tools if tools is not None else FakeToolRunner(),
    )
