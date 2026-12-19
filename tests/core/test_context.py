"""AnalysisContext bundles the image and the domain-facing ports."""

from unittest.mock import create_autospec

from regis.core.domain.context import AnalysisContext
from regis.core.model.image_reference import ImageReference
from regis.core.ports.image_inspector import ImageInspector
from regis.core.ports.tool_runner import ToolRunner


def test_analysis_context_holds_image_and_ports() -> None:
    # Field set catches an added/removed/renamed field.
    assert set(AnalysisContext.__dataclass_fields__) == {
        "image",
        "inspector",
        "tools",
        "metadata",
        "upstream_lookup",
        "vex_documents",
    }

    # Construction + attribute round-trip exercises the dataclass itself.
    image = ImageReference(registry="docker.io", repository="library/nginx", tag="1.27")
    inspector = create_autospec(ImageInspector, instance=True)
    tools = create_autospec(ToolRunner, instance=True)
    ctx = AnalysisContext(image=image, inspector=inspector, tools=tools)
    assert ctx.image is image
    assert ctx.inspector is inspector
    assert ctx.tools is tools
    assert ctx.metadata == {}
    # Built by hand, a context knows no upstream and reads the image itself.
    assert ctx.upstream().image is None
    assert ctx.upstream_inspector() is inspector


def _ctx(metadata):
    image = ImageReference(registry="docker.io", repository="library/nginx", tag="1.27")
    return AnalysisContext(
        image=image,
        inspector=create_autospec(ImageInspector, instance=True),
        tools=create_autospec(ToolRunner, instance=True),
        metadata=metadata,
    )


def test_inputs_reads_the_analyzer_namespace() -> None:
    ctx = _ctx(
        {
            "analyzers": {"endoflife": {"product": "nodejs"}},
            "ci": {"platform": "github"},
        }
    )
    assert ctx.inputs("endoflife") == {"product": "nodejs"}
    assert ctx.inputs("freshness") == {}


def test_inputs_ignores_a_namespace_of_the_wrong_shape() -> None:
    assert _ctx({"analyzers": "nodejs"}).inputs("endoflife") == {}
    assert _ctx({"analyzers": {"endoflife": "nodejs"}}).inputs("endoflife") == {}
