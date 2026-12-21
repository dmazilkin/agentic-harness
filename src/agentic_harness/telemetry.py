import json
from datetime import datetime, timezone
from pathlib import Path

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    SimpleSpanProcessor,
    SpanExporter,
    SpanExportResult,
)

_PROVIDER: TracerProvider | None = None


def _ns_to_iso(ns: int | None) -> str | None:
    if ns is None:
        return None
    return datetime.fromtimestamp(ns / 1_000_000_000, tz=timezone.utc).isoformat()


def _span_to_dict(span: ReadableSpan) -> dict:
    ctx = span.context
    duration_ms = None
    if span.start_time is not None and span.end_time is not None:
        duration_ms = round((span.end_time - span.start_time) / 1_000_000, 3)

    return {
        "name": span.name,
        "trace_id": f"{ctx.trace_id:032x}" if ctx else None,
        "span_id": f"{ctx.span_id:016x}" if ctx else None,
        "parent_span_id": f"{span.parent.span_id:016x}" if span.parent else None,
        "kind": span.kind.name,
        "start_time": _ns_to_iso(span.start_time),
        "end_time": _ns_to_iso(span.end_time),
        "duration_ms": duration_ms,
        "status": {
            "code": span.status.status_code.name,
            "description": span.status.description,
        },
        "attributes": dict(span.attributes) if span.attributes else {},
        "events": [
            {
                "name": event.name,
                "timestamp": _ns_to_iso(event.timestamp),
                "attributes": dict(event.attributes) if event.attributes else {},
            }
            for event in span.events
        ],
        "resource": dict(span.resource.attributes) if span.resource.attributes else {},
    }


class JsonlSpanExporter(SpanExporter):
    """Exports finished OpenTelemetry spans as flat JSON lines (.jsonl)."""

    def __init__(self, log_path: Path) -> None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self._file = log_path.open("a", encoding="utf-8")

    def export(self, spans) -> SpanExportResult:
        if self._file.closed:
            return SpanExportResult.FAILURE
        for span in spans:
            self._file.write(
                json.dumps(_span_to_dict(span), ensure_ascii=False, default=str) + "\n"
            )
        self._file.flush()
        return SpanExportResult.SUCCESS

    def shutdown(self) -> None:
        if not self._file.closed:
            self._file.flush()
            self._file.close()


def setup_telemetry(
    service_name: str = "agentic-harness",
    log_dir: Path | str = "logs",
) -> Path:
    """Configure OpenTelemetry tracing to write spans into a .jsonl file."""
    global _PROVIDER

    timestamp = datetime.now(tz=timezone.utc).strftime("%Y%m%d-%H%M%S")
    log_path = Path(log_dir) / f"trace-{timestamp}.jsonl"

    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    provider.add_span_processor(SimpleSpanProcessor(JsonlSpanExporter(log_path)))

    trace.set_tracer_provider(provider)
    _PROVIDER = provider
    return log_path


def shutdown_telemetry() -> None:
    """Flush and shut down the configured tracer provider."""
    global _PROVIDER
    if _PROVIDER is not None:
        _PROVIDER.shutdown()
        _PROVIDER = None


def get_tracer(name: str = "agentic_harness") -> trace.Tracer:
    return trace.get_tracer(name)
