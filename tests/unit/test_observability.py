"""Tests for structured tracing and process-local metrics."""
import json
import logging

import pytest

from app.observability import (
    JsonFormatter,
    OperationalMetrics,
    parent_span_id_var,
    span_id_var,
    trace_span,
)


def test_metrics_aggregate_counters_and_latency() -> None:
    registry = OperationalMetrics()
    registry.increment("requests_total", route="/health", status="200")
    registry.observe("request_duration_seconds", 0.125, route="/health")
    snapshot = registry.snapshot()
    assert snapshot["counters"][0]["value"] == 1
    assert snapshot["latencies"][0]["max_seconds"] == 0.125


def test_trace_span_records_failure_and_reraises() -> None:
    with pytest.raises(ValueError):
        with trace_span("unit", "failure_case"):
            raise ValueError("expected test failure")


def test_nested_spans_preserve_parent_linkage() -> None:
    with trace_span("workflow", "execute"):
        workflow_span = span_id_var.get()
        with trace_span("rag", "retrieve"):
            assert span_id_var.get() != workflow_span
            assert parent_span_id_var.get() == workflow_span
        assert span_id_var.get() == workflow_span


def test_json_formatter_emits_operational_fields() -> None:
    record = logging.LogRecord("app", logging.INFO, "", 1, "request.done", (), None)
    record.event = "request.done"
    record.route = "/health"
    rendered = json.loads(JsonFormatter().format(record))
    assert rendered["message"] == "request.done"
    assert rendered["route"] == "/health"
    assert "request_id" in rendered
    assert "trace_id" in rendered
    assert "span_id" in rendered
    assert "parent_span_id" in rendered
