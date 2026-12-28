"""FastAPI integration tests for validation and bearer authentication."""
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app

client = TestClient(app)


def test_health_endpoint_is_public() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_workflow_requires_bearer_token() -> None:
    response = client.post("/api/v1/workflow", json={"query": "remote work policy"})
    assert response.status_code == 401


def test_authenticated_workflow_returns_structured_result() -> None:
    token = get_settings().demo_bearer_token.get_secret_value()
    response = client.post(
        "/api/v1/workflow",
        headers={"Authorization": f"Bearer {token}"},
        json={"query": "remote work policy"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["tool"] == "retrieve_employee_policy"
    assert "POL-002" in body["sources"]


def test_query_length_is_validated() -> None:
    response = client.post(
        "/api/v1/workflow",
        headers={"Authorization": "Bearer change-me-locally"},
        json={"query": "x" * 2001},
    )
    assert response.status_code == 422
