"""Export of the spans over OTLP, switched on by the standard OpenTelemetry variables.

The SDK and the exporter come with the ``otel`` extra and are imported only when
an endpoint is set. Nothing here may change the outcome of a run: a failure is
logged, and the flush at the end is bounded.
"""

from __future__ import annotations

import logging
import os
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from importlib.metadata import version
from typing import TYPE_CHECKING

from opentelemetry import trace

if TYPE_CHECKING:
    from opentelemetry.sdk.trace import TracerProvider

logger = logging.getLogger(__name__)

#: Seconds allowed to the last export, once the work is done.
FLUSH_TIMEOUT = 5.0


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _enabled() -> bool:
    if _env("OTEL_SDK_DISABLED").lower() == "true":
        return False
    exporters = _env("OTEL_TRACES_EXPORTER") or "otlp"
    if "otlp" not in [name.strip() for name in exporters.split(",")]:
        return False
    return bool(
        _env("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")
        or _env("OTEL_EXPORTER_OTLP_ENDPOINT")
    )


def _provider() -> TracerProvider | None:
    """Build the tracer provider, or return None and say why nothing is exported."""
    if not _enabled():
        return None
    protocol = (
        _env("OTEL_EXPORTER_OTLP_TRACES_PROTOCOL")
        or _env("OTEL_EXPORTER_OTLP_PROTOCOL")
        or "http/protobuf"
    )
    if protocol != "http/protobuf":
        logger.warning(
            "No trace exported: regis speaks OTLP over http/protobuf, not %s", protocol
        )
        return None
    try:
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
            OTLPSpanExporter,
        )
        from opentelemetry.sdk.resources import OTELResourceDetector, Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
    except ImportError:
        logger.warning(
            "No trace exported: an OTLP endpoint is set, but the SDK is not installed "
            "(pip install 'regis[otel]')"
        )
        return None
    try:
        # What the operator declares in OTEL_RESOURCE_ATTRIBUTES or
        # OTEL_SERVICE_NAME wins over what regis says of itself.
        declared = dict(OTELResourceDetector().detect().attributes)
        attributes = {
            **Resource.create().attributes,
            "service.name": "regis",
            "service.version": version("regis"),
            **declared,
        }
        if "service.instance.id" not in declared:
            # The SDK draws a random one per process: with one process per image,
            # every metric derived from the spans would start a new series.
            attributes.pop("service.instance.id", None)
        provider = TracerProvider(resource=Resource(attributes), shutdown_on_exit=False)
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    except Exception as exc:  # noqa: BLE001 - a wrong setting never stops a run
        logger.warning("No trace exported: %s", exc)
        return None
    return provider


def _bounded(call: Callable[[], None], timeout: float) -> bool:
    """Run *call* in a daemon thread; return whether it ended within *timeout*."""
    # The SDK's own timeouts do not add up to a bound: a retry may outlive them.
    thread = threading.Thread(target=call, name="regis-otel-flush", daemon=True)
    thread.start()
    thread.join(timeout)
    return not thread.is_alive()


@contextmanager
def exporting() -> Iterator[None]:
    """Export the spans ended in this block, when the environment asks for it."""
    provider = _provider()
    if provider is None:
        yield
        return
    trace.set_tracer_provider(provider)
    try:
        yield
    finally:
        if not _bounded(provider.shutdown, FLUSH_TIMEOUT):
            logger.warning(
                "Traces not fully exported: the collector did not answer within %gs",
                FLUSH_TIMEOUT,
            )
