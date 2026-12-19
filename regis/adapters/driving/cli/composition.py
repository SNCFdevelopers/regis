"""Composition root: assemble an AnalyzeImage from creds + driven adapters.

This is the one place that knows the concrete adapter types. It hands the
use-case **callables** (not adapter types) so ``core/application`` stays free of
adapter imports.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import cast

import click

from regis.adapters.driven.http.document_fetcher import RequestsDocumentFetcher
from regis.adapters.driven.playbook.oci import OciPlaybookStore
from regis.adapters.driven.registry.auth import resolve_credentials
from regis.adapters.driven.registry.caching_image_inspector import (
    CachingImageInspector,
)
from regis.adapters.driven.registry.client import RegistryClient
from regis.adapters.driven.registry.mirrors import mirrors_from_env, through_mirror
from regis.adapters.driven.registry.regctl_image_inspector import RegctlImageInspector
from regis.adapters.driven.report.file_report_sink import FileReportSink
from regis.adapters.driven.report.presentation_renderer import (
    CookiecutterPresentationRenderer,
)
from regis.adapters.driven.tools.caching_tool_runner import CachingToolRunner
from regis.adapters.driven.tools.subprocess_tool_runner import SubprocessToolRunner
from regis.core.application.analyze_image import AnalyzeImage
from regis.core.application.evaluate import Evaluate
from regis.core.model.image_reference import ImageReference
from regis.core.domain.vex import VexDocument
from regis.core.ports.image_inspector import ImageInspector
from regis.core.ports.tool_runner import ToolRunner


def build_analyze_image(
    username: str | None,
    password: str | None,
    *,
    output_dir_template: str = "reports/{registry}/{repository}/{digest}",
    output_template: str | None = None,
    theme: str = "default",
    pretty: bool = True,
    sections: str = "all",
    allow_remote_templates: bool = False,
    tool_timeout: int = 300,
    auths: Sequence[str] | None = None,
    vex_documents: tuple[VexDocument, ...] = (),
) -> AnalyzeImage:
    """Wire an AnalyzeImage for the given registry credentials.

    - ``tools``: a shared, stateless SubprocessToolRunner (creds live here).
    - ``inspector_factory``: a fresh regctl ImageInspector per image (creds captured).
    - ``sink``: a FileReportSink configured with the given output template and options.
    - ``auths``: the ``--auth`` values, read again for the upstream's own registry.
    """

    def _client(image: ImageReference) -> RegistryClient:
        return RegistryClient(
            registry=image.registry,
            repository=image.repository,
            username=username,
            password=password,
        )

    def _inspector(image: ImageReference) -> ImageInspector:
        return CachingImageInspector(RegctlImageInspector(_client(image)))

    # Read once, so a malformed value fails the run before any analyzer starts.
    try:
        mirrors = mirrors_from_env()
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc

    def _upstream_inspector(upstream: ImageReference) -> ImageInspector:
        # A pull-through cache, when configured, serves the upstream instead of
        # its registry (REGIS_UPSTREAM_MIRRORS), so a fleet stays under the quota.
        image = through_mirror(upstream, mirrors)
        # The analyzed registry's credentials never reach the upstream one: the
        # upstream gets only those resolved for the host it is read from
        # (--auth docker.io=…, DOCKER_HUB_*, or the cache's own).
        user, secret = resolve_credentials(
            image.registry, list(auths) if auths else None
        )
        return CachingImageInspector(
            RegctlImageInspector(
                RegistryClient(
                    registry=image.registry,
                    repository=image.repository,
                    username=user,
                    password=secret,
                )
            )
        )

    def _decorate_tools(base: ToolRunner, share: bool) -> ToolRunner:
        # The composition root always supplies a SubprocessToolRunner as `tools`;
        # cast narrows the port type for the decorator's extended methods.
        return CachingToolRunner(cast(SubprocessToolRunner, base), share)

    sink = FileReportSink(
        output_dir_template=output_dir_template,
        output_template=output_template,
        theme=theme,
        pretty=pretty,
        sections=sections,
    )
    presentation = CookiecutterPresentationRenderer(
        output_dir_template=output_dir_template, allow_remote=allow_remote_templates
    )

    return AnalyzeImage(
        tools=SubprocessToolRunner(username, password, tool_timeout),
        tools_decorator=_decorate_tools,
        inspector_factory=_inspector,
        sink=sink,
        presentation=presentation,
        document_fetcher=RequestsDocumentFetcher(),
        upstream_inspector_factory=_upstream_inspector,
        vex_documents=vex_documents,
    )


def build_evaluate(
    *,
    output_dir_template: str = "reports/dry-run/{timestamp}",
    output_template: str | None = None,
    theme: str = "default",
    pretty: bool = True,
    sections: str = "all",
    allow_remote_templates: bool = False,
) -> Evaluate:
    """Wire an Evaluate use-case with a FileReportSink for the dry-run path.

    No registry credentials are needed: ``evaluate`` re-reads a local report
    file rather than hitting a registry.
    """
    sink = FileReportSink(
        output_dir_template=output_dir_template,
        output_template=output_template,
        theme=theme,
        pretty=pretty,
        sections=sections,
    )
    presentation = CookiecutterPresentationRenderer(
        output_dir_template=output_dir_template, allow_remote=allow_remote_templates
    )
    return Evaluate(sink=sink, presentation=presentation)


def build_playbook_store() -> OciPlaybookStore:
    """Wire the store that pulls signed playbooks from a registry and pushes them."""
    return OciPlaybookStore()
