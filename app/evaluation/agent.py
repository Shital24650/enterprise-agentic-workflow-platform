"""Offline evaluation for tool selection and end-to-end task completion."""
from __future__ import annotations

from collections.abc import Sequence

from app.agents.graph import run_workflow


def evaluate_agent(cases: Sequence[dict[str, str]]) -> dict[str, float | int]:
    """Evaluate labeled queries in deterministic local mode, independent of MCP uptime."""
    if not cases:
        return {
            "examples": 0,
            "tool_selection_accuracy": 0.0,
            "task_completion_rate": 0.0,
            "agent_failure_rate": 0.0,
        }
    correct_tools = 0
    completed = 0
    failures = 0
    for index, case in enumerate(cases):
        result = run_workflow(
            case["query"],
            request_id=f"eval-{index:03d}",
            enable_rag=False,
            enable_mcp=False,
        )
        correct_tools += result.get("selected_tool") == case["expected_tool"]
        has_expected_source = case["expected_source"] in result.get("sources", [])
        completed += result.get("status") == "completed" and has_expected_source
        failures += result.get("status") in {"failed", "tool_error", "invalid"}
    total = len(cases)
    return {
        "examples": total,
        "tool_selection_accuracy": correct_tools / total,
        "task_completion_rate": completed / total,
        "agent_failure_rate": failures / total,
    }
