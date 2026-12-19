"""OpenTelemetry setup and the small helpers the rest of the code uses.

One incident is one trace. The context travels as a W3C ``traceparent`` string in the incident
row, in Redis Streams message headers and in MCP request metadata.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Span, SpanKind, Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

_propagator = TraceContextTextMapPropagator()


def setup_tracing(service: str) -> None:
    """Exports only when ``OTEL_EXPORTER_OTLP_ENDPOINT`` is set; otherwise spans are no-ops."""
    if not os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"):
        return
    provider = TracerProvider(resource=Resource.create({"service.name": service}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)


@contextmanager
def span(
    name: str,
    attributes: dict[str, Any] | None = None,
    parent: str | None = None,
    kind: SpanKind = SpanKind.INTERNAL,
) -> Iterator[Span]:
    context = _propagator.extract({"traceparent": parent}) if parent else None
    attrs = {k: v for k, v in (attributes or {}).items() if v is not None}
    tracer = trace.get_tracer("clustermedic")
    with tracer.start_as_current_span(name, context=context, kind=kind, attributes=attrs) as current:
        try:
            yield current
        except BaseException as exc:
            current.set_status(Status(StatusCode.ERROR, type(exc).__name__))
            raise


def traceparent() -> str | None:
    carrier: dict[str, str] = {}
    _propagator.inject(carrier)
    return carrier.get("traceparent")
