"""FastAPI integration tests for validation and configured bearer authentication."""
import secrets

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.agents import nodes
from app.api import auth
from app.config import get_settings
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def configure_test_bearer(monkeypatch):
    """Use an ephemeral test token and isolate persistent Chroma state."""
    test_token = secrets.token_urlsafe(32)
    monkeypatch.setattr(
        auth,
        "get_settings",
        lambda: get_settings().model_copy(
            update={"demo_bearer_token": SecretStr(test_token)}
        ),
    )

    class EmptyRAG:
        def search(self, query: str, *, top_k: int = 4):
            return []

        @property
        def has_documents(self):
            return False

    monkeypatch.setattr(nodes, "get_rag_pipeline", lambda: EmptyRAG())
    return test_token


def test_health_endpoint_is_public() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_workflow_requires_bearer_token() -> None:
    response = client.post("/api/v1/workflow", json={"query": "remote work policy"})
    assert response.status_code == 401


def test_authenticated_workflow_returns_structured_result(configure_test_bearer: str) -> None:
    correlation_id = "test-correlation-123"
    response = client.post(
        "/api/v1/workflow",
        headers={
            "Authorization": f"Bearer {configure_test_bearer}",
            "X-Request-ID": correlation_id,
        },
        json={"query": "remote work policy"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == correlation_id
    assert response.headers["X-Trace-ID"]
    body = response.json()
    assert body["request_id"] == correlation_id
    assert body["status"] == "completed"
    assert body["tool"] == "retrieve_employee_policy"
    assert "POL-002" in body["sources"]


def test_query_length_is_validated(configure_test_bearer: str) -> None:
    response = client.post(
        "/api/v1/workflow",
        headers={"Authorization": f"Bearer {configure_test_bearer}"},
        json={"query": "x" * 2001},
    )
    assert response.status_code == 422


def test_demo_auth_fails_closed_without_configured_secret(monkeypatch) -> None:
    monkeypatch.setattr(
        auth,
        "get_settings",
        lambda: get_settings().model_copy(update={"demo_bearer_token": SecretStr("")}),
    )
    response = client.post(
        "/api/v1/workflow",
        headers={"Authorization": "Bearer anything"},
        json={"query": "remote work policy"},
    )
    assert response.status_code == 503
