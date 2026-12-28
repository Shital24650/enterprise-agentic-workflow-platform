"""Golden dataset size and offline agent metric tests."""
from app.evaluation.agent import evaluate_agent
from app.evaluation.golden_dataset import GOLDEN_CASES


def test_golden_dataset_has_at_least_twenty_cases() -> None:
    assert len(GOLDEN_CASES) >= 20


def test_agent_evaluation_returns_bounded_metrics() -> None:
    metrics = evaluate_agent(GOLDEN_CASES)
    assert metrics["examples"] == 20
    for key in ("tool_selection_accuracy", "task_completion_rate", "agent_failure_rate"):
        assert 0.0 <= metrics[key] <= 1.0
