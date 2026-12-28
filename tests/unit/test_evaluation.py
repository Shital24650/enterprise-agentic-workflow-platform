"""Golden dataset size and offline agent metric tests."""
from app.evaluation.agent import evaluate_agent
from app.evaluation.golden_dataset import GOLDEN_CASES


def test_golden_dataset_has_at_least_twenty_cases() -> None:
    assert len(GOLDEN_CASES) >= 20


def test_agent_evaluation_returns_bounded_metrics() -> None:
    metrics = evaluate_agent(GOLDEN_CASES)
    assert metrics["examples"] == 20
    for key in (
        "tool_selection_accuracy",
        "task_completion_rate",
        "agent_failure_rate",
    ):
        assert 0.0 <= metrics[key] <= 1.0


def test_baseline_golden_set_is_routed_and_completed() -> None:
    metrics = evaluate_agent(GOLDEN_CASES)
    assert metrics["tool_selection_accuracy"] == 1.0
    assert metrics["task_completion_rate"] == 1.0
    assert metrics["agent_failure_rate"] == 0.0
    print("AGENT_GOLDEN_METRICS", metrics)


def test_agent_evaluation_is_independent_of_persistent_chroma_index(monkeypatch) -> None:
    from app.agents import nodes

    def unexpected_rag_access():
        raise AssertionError("golden tool evaluation must not depend on local Chroma data")

    monkeypatch.setattr(nodes, "get_rag_pipeline", unexpected_rag_access)
    metrics = evaluate_agent(GOLDEN_CASES)
    assert metrics["tool_selection_accuracy"] == 1.0
    assert metrics["task_completion_rate"] == 1.0
