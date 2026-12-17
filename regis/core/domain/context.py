"""AnalysisContext — the capabilities bundle passed to an analyzer."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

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

    def inputs(self, analyzer: str) -> Mapping[str, Any]:
        """Return the ``--meta`` values under ``analyzers.<analyzer>``, empty when absent."""
        analyzers = self.metadata.get("analyzers")
        values = analyzers.get(analyzer) if isinstance(analyzers, Mapping) else None
        return values if isinstance(values, Mapping) else {}
