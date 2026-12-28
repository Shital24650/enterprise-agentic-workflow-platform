"""Readiness and metrics endpoint tests."""
from fastapi.testclient import TestClient

from app import main
from app.main import app

client = TestClient(app)


def test_readiness_endpoint_reports_local_dependencies(monkeypatch) -> None:
    class ReadyRAG:
        @property
        def has_documents(self):
            return False

    monkeypatch.setattr(main, "get_rag_pipeline", lambda: ReadyRAG())
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["checks"]["chroma"] == "ok"


def test_readiness_endpoint_fails_closed_when_chroma_unavailable(monkeypatch) -> None:
    def unavailable():
        raise RuntimeError("synthetic unavailable")

    monkeypatch.setattr(main, "get_rag_pipeline", unavailable)
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


def test_metrics_endpoint_returns_snapshot() -> None:
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "counters" in response.json()
    assert "latencies" in response.json()


def test_request_and_trace_ids_are_preserved_in_response_headers() -> None:
    response = client.get(
        "/health",
        headers={"X-Request-ID": "client-request-42", "X-Trace-ID": "client-trace-42"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "client-request-42"
    assert response.headers["X-Trace-ID"] == "client-trace-42"
