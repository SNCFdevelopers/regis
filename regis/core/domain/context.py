"""AnalysisContext — the capabilities bundle passed to an analyzer."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from regis.core.domain.upstream import Upstream, UpstreamLookup
from regis.core.domain.vex import VexDocument
from regis.core.model.image_reference import ImageReference
from regis.core.ports.image_inspector import ImageInspector
from regis.core.ports.tool_runner import ToolRunner


@dataclass
class AnalysisContext:
    """What an analyzer receives: the image under analysis and the ports it may use."""

    image: ImageReference
    inspector: ImageInspector
    tools: ToolRunner
    #: The run's ``--meta`` values. An analyzer reads its own inputs with :meth:`inputs`.
    metadata: Mapping[str, Any] = field(default_factory=dict)
    #: Shared by the run's analyzers; None in a context built by hand (no upstream).
    upstream_lookup: UpstreamLookup | None = None
    #: OpenVEX documents the operator gave the run (``regis analyze --vex``).
    vex_documents: tuple[VexDocument, ...] = ()

    def inputs(self, analyzer: str) -> Mapping[str, Any]:
        """Return the ``--meta`` values under ``analyzers.<analyzer>``, empty when absent."""
        analyzers = self.metadata.get("analyzers")
        values = analyzers.get(analyzer) if isinstance(analyzers, Mapping) else None
        return values if isinstance(values, Mapping) else {}

    def upstream(self) -> Upstream:
        """Return the upstream project of the image (#991); empty when none is known."""
        if self.upstream_lookup is None:
            return Upstream()
        return self.upstream_lookup.upstream()

    def upstream_inspector(self) -> ImageInspector:
        """Return an inspector on the upstream repository, else on the image's own.

        The project analyzers read tags and ``latest`` through it, so a mirror is
        judged by what its upstream released, not by what the importer copied.
        """
        if self.upstream_lookup is None:
            return self.inspector
        return self.upstream_lookup.upstream_inspector() or self.inspector
