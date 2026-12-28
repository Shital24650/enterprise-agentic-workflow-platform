"""Structured tracing, optional OpenTelemetry export and bounded process-local metrics."""
from __future__ import annotations

import contextvars
import json
import logging
import threading
import time
from collections import defaultdict, deque
from collections.abc import Iterator
from contextlib import contextmanager
from uuid import uuid4

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")
trace_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("trace_id", default="-")
span_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("span_id", default="-")
parent_span_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "parent_span_id", default="-"
)
logger = logging.getLogger("app")
_otel_tracer = None

ALLOWED_METRICS = {
    "operation_total",
    "operation_duration_seconds",
    "http_requests_total",
    "http_request_duration_seconds",
}
ALLOWED_LABEL_KEYS = {"component", "operation", "status", "route", "method"}
LABEL_VALUES = {
    "component": {
        "http", "langgraph", "langgraph.node", "rag", "mcp", "mcp.server", "knowledge_graph",
        "local_fallback", "oauth", "unit", "other",
    },
    "operation": {
        "workflow.execute", "validate", "classify", "retrieve_rag", "retrieve_ontology",
        "invoke_tool", "answer",
        "retrieve", "client.discover_and_call", "workflow.tool.invoke", "tool.invoke",
        "failure_case", "execute", "authorize", "token.exchange", "callback",
        "userinfo.verify", "session", "logout", "server.search_documents",
        "server.get_employee_policy", "server.search_tickets", "sparql.query", "other",
    },
    "status": {"ok", "error", "2xx", "3xx", "4xx", "5xx", "other"},
    "route": {
        "/health", "/ready", "/metrics", "/api/v1/workflow", "/oauth/authorize",
        "/oauth/callback", "/oauth/session", "/oauth/logout", "unmatched", "other",
    },
    "method": {"GET", "POST", "PUT", "DELETE", "PATCH", "other"},
}


class JsonFormatter(logging.Formatter):
    """Emit one JSON object per log record without serializing request payloads."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
            "trace_id": trace_id_var.get(),
            "span_id": span_id_var.get(),
            "parent_span_id": parent_span_id_var.get(),
        }
        for key in ("event", "component", "operation", "duration_ms", "status", "route"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        if record.exc_info:
            payload["exception_type"] = record.exc_info[0].__name__
        return json.dumps(payload, separators=(",", ":"), default=str)


class OperationalMetrics:
    """Thread-safe metrics with strict names, label keys, values and series limits."""

    def __init__(self, sample_limit: int = 2048, max_series: int = 128) -> None:
        if sample_limit < 1 or max_series < 1:
            raise ValueError("sample_limit and max_series must be positive")
        self._lock = threading.Lock()
        self._max_series = max_series
        self._dropped_samples = 0
        self._counters: dict[tuple[str, tuple[tuple[str, str], ...]], int] = defaultdict(int)
        self._latencies: dict[
            tuple[str, tuple[tuple[str, str], ...]], deque[float]
        ] = defaultdict(lambda: deque(maxlen=sample_limit))

    @staticmethod
    def _normalize_labels(labels: dict[str, str] | None) -> tuple[tuple[str, str], ...]:
        labels = labels or {}
        unknown = set(labels) - ALLOWED_LABEL_KEYS
        if unknown:
            raise ValueError(f"unsupported metric labels: {', '.join(sorted(unknown))}")
        normalized = []
        for key, raw in labels.items():
            value = str(raw)
            if key == "status" and value.isdigit():
                value = f"{value[0]}xx" if value[0] in "2345" else "other"
            if key == "method":
                value = value.upper()
            if value not in LABEL_VALUES[key]:
                value = "other"
            normalized.append((key, value))
        return tuple(sorted(normalized))

    def _bounded_key(self, name: str, labels: dict[str, str] | None):
        if name not in ALLOWED_METRICS:
            raise ValueError(f"unsupported metric name: {name}")
        key = (name, self._normalize_labels(labels))
        all_keys = set(self._counters) | set(self._latencies)
        metric_keys = {item for item in all_keys if item[0] == name}
        if key not in metric_keys and len(metric_keys) >= self._max_series:
            return None
        return key

    def increment(self, name: str, value: int = 1, **labels: str) -> None:
        if value < 0:
            raise ValueError("counter increments must be non-negative")
        with self._lock:
            key = self._bounded_key(name, labels)
            if key is not None:
                self._counters[key] += value
            else:
                self._dropped_samples += 1

    def observe(self, name: str, seconds: float, **labels: str) -> None:
        with self._lock:
            key = self._bounded_key(name, labels)
            if key is not None:
                self._latencies[key].append(max(0.0, seconds))
            else:
                self._dropped_samples += 1

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            counters = [
                {"name": key[0], "labels": dict(key[1]), "value": value}
                for key, value in self._counters.items()
            ]
            latencies = []
            for key, samples in self._latencies.items():
                ordered = sorted(samples)
                count = len(ordered)
                p95_index = min(count - 1, int(count * 0.95))
                latencies.append({
                    "name": key[0],
                    "labels": dict(key[1]),
                    "count": count,
                    "sum_seconds": round(sum(ordered), 6),
                    "max_seconds": round(ordered[-1], 6) if ordered else 0.0,
                    "p50_seconds": round(ordered[(count - 1) // 2], 6) if ordered else 0.0,
                    "p95_seconds": round(ordered[p95_index], 6) if ordered else 0.0,
                })
            dropped_samples = self._dropped_samples
        return {
            "counters": counters,
            "latencies": latencies,
            "dropped_samples": dropped_samples,
        }


metrics = OperationalMetrics()


def configure_otel(enabled: bool, endpoint: str | None, service_name: str) -> bool:
    """Enable optional OTLP/HTTP export; remain functional if SDK/exporter is unavailable."""
    global _otel_tracer
    _otel_tracer = None
    if not enabled:
        return False
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
        exporter = OTLPSpanExporter(endpoint=endpoint) if endpoint else OTLPSpanExporter()
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)
        _otel_tracer = trace.get_tracer("enterprise-agentic-workflow")
        return True
    except Exception as exc:
        logger.warning(
            "otel.exporter.disabled",
            extra={"event": "otel.exporter.disabled", "status": type(exc).__name__},
        )
        return False


@contextmanager
def trace_span(component: str, operation: str) -> Iterator[None]:
    """Emit a correlated span with parent linkage and record duration/outcome."""
    trace_token = None
    if trace_id_var.get() == "-":
        trace_token = trace_id_var.set(str(uuid4()))

    parent_span_id = span_id_var.get()
    span_id = uuid4().hex
    span_token = span_id_var.set(span_id)
    parent_token = parent_span_id_var.set(parent_span_id)
    started = time.perf_counter()
    fields = {
        "component": component,
        "operation": operation,
        "span_id": span_id,
        "parent_span_id": parent_span_id,
    }
    logger.info("span.started", extra={"event": "span.started", **fields})
    outcome = "ok"
    otel_context = None
    try:
        if _otel_tracer is not None:
            otel_context = _otel_tracer.start_as_current_span(operation)
            otel_span = otel_context.__enter__()
            otel_span.set_attribute("component", component)
            otel_span.set_attribute("request.id", request_id_var.get())
            otel_span.set_attribute("request.trace_id", trace_id_var.get())
        yield
    except BaseException as exc:
        outcome = "error"
        if otel_context is not None:
            otel_context.__exit__(type(exc), exc, exc.__traceback__)
            otel_context = None
        logger.exception("span.failed", extra={"event": "span.failed", **fields})
        raise
    finally:
        if otel_context is not None:
            otel_context.__exit__(None, None, None)
        elapsed = time.perf_counter() - started
        metrics.increment(
            "operation_total", component=component, operation=operation, status=outcome
        )
        metrics.observe(
            "operation_duration_seconds", elapsed, component=component, operation=operation
        )
        logger.info(
            "span.finished",
            extra={
                "event": "span.finished",
                **fields,
                "duration_ms": round(elapsed * 1000, 3),
                "status": outcome,
            },
        )
        parent_span_id_var.reset(parent_token)
        span_id_var.reset(span_token)
        if trace_token is not None:
            trace_id_var.reset(trace_token)


def configure_logging(level: str = "INFO") -> None:
    """Configure a single JSON stream handler for application logs."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())
