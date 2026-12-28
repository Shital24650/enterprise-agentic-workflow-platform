"""Workflow retry and execution-limit tests."""
from app.agents.graph import run_workflow
from app.mcp import tools


def test_tool_failure_is_retried_once_then_recovers(monkeypatch) -> None:
    original = tools.TOOL_REGISTRY["retrieve_employee_policy"]
    calls = {"count": 0}

    def flaky(query: str):
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("synthetic transient failure")
        return original(query)

    monkeypatch.setitem(tools.TOOL_REGISTRY, "retrieve_employee_policy", flaky)
    result = run_workflow("remote work policy")
    assert calls["count"] == 2
    assert result["status"] == "completed"
    assert result["attempts"] == 2


def test_execution_limit_stops_before_tool_invocation() -> None:
    result = run_workflow("remote work policy", max_steps=1)
    assert result["status"] == "failed"
    assert "execution step limit reached" in result["errors"]



def test_rag_execution_limit_terminates_without_tool_fallback() -> None:
    result = run_workflow("remote work policy", max_steps=2)
    assert result["status"] == "failed"
    assert result["selected_tool"] == "retrieve_employee_policy"
    assert "execution step limit reached" in result["errors"]
