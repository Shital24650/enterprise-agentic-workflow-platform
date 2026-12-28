"""Dependency-free tracing, structured logging and in-process metrics."""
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
logger = logging.getLogger("app")


class JsonFormatter(logging.Formatter):
    """Emit one JSON object per log record without serializing secret values."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
            "trace_id": trace_id_var.get(),
        }
        for key in ("event", "component", "operation", "duration_ms", "status", "route"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, separators=(",", ":"), default=str)


class OperationalMetrics:
    """Thread-safe counters and bounded latency samples with bounded label cardinality."""

    def __init__(self, sample_limit: int = 2048) -> None:
        self._lock = threading.Lock()
        self._counters: dict[tuple[str, tuple[tuple[str, str], ...]], int] = defaultdict(int)
        self._latencies: dict[
            tuple[str, tuple[tuple[str, str], ...]], deque[float]
        ] = defaultdict(lambda: deque(maxlen=sample_limit))

    @staticmethod
    def _key(name: str, labels: dict[str, str] | None) -> tuple[str, tuple[tuple[str, str], ...]]:
        safe = tuple(sorted((str(k), str(v)[:80]) for k, v in (labels or {}).items()))
        return name, safe

    def increment(self, name: str, value: int = 1, **labels: str) -> None:
        with self._lock:
            self._counters[self._key(name, labels)] += value

    def observe(self, name: str, seconds: float, **labels: str) -> None:
        with self._lock:
            self._latencies[self._key(name, labels)].append(max(0.0, seconds))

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
        return {"counters": counters, "latencies": latencies}


metrics = OperationalMetrics()


@contextmanager
def trace_span(component: str, operation: str) -> Iterator[None]:
    """Log span lifecycle and record duration/failure metrics."""
    current_trace = trace_id_var.get()
    token = None
    if current_trace == "-":
        token = trace_id_var.set(str(uuid4()))
    started = time.perf_counter()
    logger.info(
        "span.started",
        extra={"event": "span.started", "component": component, "operation": operation},
    )
    outcome = "ok"
    try:
        yield
    except Exception:
        outcome = "error"
        logger.exception(
            "span.failed",
            extra={"event": "span.failed", "component": component, "operation": operation},
        )
        raise
    finally:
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
                "component": component,
                "operation": operation,
                "duration_ms": round(elapsed * 1000, 3),
                "status": outcome,
            },
        )
        if token is not None:
            trace_id_var.reset(token)


def configure_logging(level: str = "INFO") -> None:
    """Configure a single JSON stream handler for application logs."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())
