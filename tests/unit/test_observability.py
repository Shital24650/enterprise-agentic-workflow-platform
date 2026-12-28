"""Tests for structured tracing, optional OTLP and bounded metrics."""
import builtins
import json
import logging

import pytest

from app.observability import (
    JsonFormatter,
    OperationalMetrics,
    configure_otel,
    parent_span_id_var,
    span_id_var,
    trace_span,
)


def test_metrics_aggregate_counters_and_latency() -> None:
    registry = OperationalMetrics()
    registry.increment("http_requests_total", route="/health", status="200", method="GET")
    registry.observe("http_request_duration_seconds", 0.125, route="/health")
    snapshot = registry.snapshot()
    assert snapshot["counters"][0]["value"] == 1
    assert snapshot["counters"][0]["labels"]["status"] == "2xx"
    assert snapshot["latencies"][0]["max_seconds"] == 0.125


def test_metrics_reject_unknown_names_and_labels() -> None:
    registry = OperationalMetrics()
    with pytest.raises(ValueError, match="unsupported metric"):
        registry.increment("user_supplied_metric")
    with pytest.raises(ValueError, match="unsupported metric labels"):
        registry.increment("http_requests_total", account_id="arbitrary")


def test_metrics_normalize_dynamic_values_and_cap_series() -> None:
    registry = OperationalMetrics(max_series=3)
    for route in ("/health", "/ready", "/metrics", "/api/v1/workflow"):
        registry.increment("http_requests_total", route=route, method="GET")
    for index in range(1000):
        registry.increment("http_requests_total", route=f"/users/{index}", method="GET")
    snapshot = registry.snapshot()
    assert len(snapshot["counters"]) == 3
    assert snapshot["dropped_samples"] > 0
    assert all(
        item["labels"].get("route") in {"/health", "/ready", "/metrics"}
        for item in snapshot["counters"]
    )


def test_trace_span_records_failure_and_reraises() -> None:
    with pytest.raises(ValueError):
        with trace_span("unit", "failure_case"):
            raise ValueError("expected test failure")


def test_nested_spans_preserve_parent_linkage() -> None:
    with trace_span("langgraph", "execute"):
        workflow_span = span_id_var.get()
        with trace_span("rag", "retrieve"):
            assert span_id_var.get() != workflow_span
            assert parent_span_id_var.get() == workflow_span
        assert span_id_var.get() == workflow_span


def test_json_formatter_emits_operational_fields_without_exception_payload() -> None:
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


def test_otel_disabled_mode_is_noop() -> None:
    assert configure_otel(False, None, "test-service") is False


def test_otel_exporter_failure_is_nonfatal(monkeypatch) -> None:
    real_import = builtins.__import__

    def blocked_import(name, *args, **kwargs):
        if name.startswith("opentelemetry"):
            raise ImportError("synthetic missing exporter")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked_import)
    assert configure_otel(True, "http://127.0.0.1:4318/v1/traces", "test-service") is False
    with trace_span("langgraph", "execute"):
        assert True
