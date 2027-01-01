"""Spans of a run: one per analysis, one child per analyzer (issue #1023).

Only the OpenTelemetry API is used here: without the SDK an adapter installs,
every call is a no-op. The status of a span says whether regis could work,
never what it thinks of the image: a refused image is an ``OK`` span.

An analyzer often goes on without what it could not read (the report then lacks
the key, and the rule is ``incomplete``). What failed underneath is reported
with :func:`report_error` or :func:`report_failure`, so its span is an ``ERROR``
all the same.

No exception message is exported: one may quote a signed URL or a token. The
span names the kind of failure and the exception class; the report and the log
hold the message.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.trace import Span, Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from regis.core.domain.errors import NotFoundError, PlaybookError, error_kind

#: A failure of a service regis queries over HTTP (endoflife.date, Docker Hub…).
SERVICE = "service"

_W3C_HEADERS = ("traceparent", "tracestate")
_DIGEST_RE = re.compile(r"(sha256|sha512)[:-]([0-9a-f]{64,128})")


class _Operation:
    """A span being recorded, and the failures reported under it."""

    def __init__(self, span: Span, image: Mapping[str, str]) -> None:
        self.span = span
        self.image = dict(image)
        # list.append is atomic: the analyzers of a run report from their threads.
        self.failures: list[tuple[str, str]] = []
        span.set_attributes(self.image)

    def close(self) -> None:
        if not self.failures:
            self.span.set_status(Status(StatusCode.OK))
            return
        # The first failure is the cause; an analyzer that raises comes after it.
        self.span.set_attribute("error.type", self.failures[0][0])
        described = dict.fromkeys(f"{kind}: {what}" for kind, what in self.failures)
        self.span.set_status(Status(StatusCode.ERROR, "; ".join(described)))


#: The operation of the current thread. A pool must run its work in a copy of the
#: context (``contextvars.copy_context().run``) for it, and the span, to follow.
_current: ContextVar[_Operation | None] = ContextVar("regis_operation", default=None)


@contextmanager
def _operation(
    name: str,
    attributes: Mapping[str, str] | None = None,
    *,
    context: Context | None = None,
) -> Iterator[None]:
    parent = _current.get()
    with trace.get_tracer("regis").start_as_current_span(
        name,
        context=context,
        attributes=attributes,
        record_exception=False,
        set_status_on_exception=False,
    ) as span:
        operation = _Operation(span, parent.image if parent else {})
        token = _current.set(operation)
        try:
            yield
        except SystemExit:
            # An exit code is a verdict on the image or on the call. Where it
            # means that regis could not work, the caller reported it.
            raise
        except BaseException as exc:
            report_error(exc, missing=True)
            raise
        finally:
            _current.reset(token)
            operation.close()


@contextmanager
def analysis(environ: Mapping[str, str]) -> Iterator[None]:
    """Record the analysis of one image, in the trace that ``TRACEPARENT`` names."""
    # The names the OpenTelemetry environment carriers give the W3C headers.
    carrier = {key: environ.get(key.upper(), "") for key in _W3C_HEADERS}
    parent = TraceContextTextMapPropagator().extract(carrier)
    with _operation("regis analyze", context=parent):
        yield


@contextmanager
def analyzer(name: str) -> Iterator[None]:
    """Record one analyzer; its failure is also one of the analysis."""
    parent = _current.get()
    operation: _Operation | None = None
    try:
        with _operation("regis analyzer", {"regis.analyzer.name": name}):
            operation = _current.get()
            yield
    finally:
        if parent and operation and operation.failures:
            parent.failures.append((operation.failures[0][0], name))


def report_failure(kind: str, what: str) -> None:
    """Say that something regis needed did not work, whatever the run makes of it.

    *what* is exported: a class or service name, never a message.
    """
    operation = _current.get()
    if operation is not None:
        operation.failures.append((kind, what))


def report_error(exc: BaseException, *, missing: bool = False) -> None:
    """Report a caught exception.

    An answer that something does not exist (no ``latest`` tag) is not a failure
    of the registry: it counts only with *missing*, when the work stops there.
    """
    if isinstance(exc, NotFoundError) and not missing:
        return
    cause = exc.__cause__
    if error_kind(exc) == "unexpected" and cause is not None:
        exc = cause
    kind = "playbook" if isinstance(exc, PlaybookError) else error_kind(exc)
    report_failure(kind, type(exc).__name__)


def set_image(registry: str, repository: str, *references: str | None) -> None:
    """Name the image of the analysis, and its digest when a reference holds one."""
    operation = _current.get()
    if operation is None:
        return
    host = "docker.io" if registry == "registry-1.docker.io" else registry
    image = {"container.image.name": f"{host}/{repository}"}
    for reference in references:
        match = _DIGEST_RE.fullmatch(reference or "")
        if match:
            image["oci.manifest.digest"] = f"{match[1]}:{match[2]}"
            break
    operation.image.update(image)
    operation.span.set_attributes(image)


def set_outcome(report: Mapping[str, Any]) -> None:
    """Record what the rules of every playbook say: failed, incomplete or passed."""
    operation = _current.get()
    if operation is None:
        return
    statuses = {
        rule.get("status")
        for playbook in report.get("playbooks") or []
        for rule in playbook.get("rules") or []
    }
    if "failed" in statuses:
        outcome = "failed"
    elif statuses & {"incomplete", "error"}:
        outcome = "incomplete"
    else:
        outcome = "passed"
    operation.span.set_attribute("regis.outcome", outcome)
