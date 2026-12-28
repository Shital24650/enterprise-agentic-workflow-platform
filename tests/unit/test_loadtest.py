"""Unit tests for deterministic load-test calculations."""
from app.loadtest import WORKLOAD, percentile


def test_workload_is_fixed_and_synthetic() -> None:
    assert len(WORKLOAD) == 4
    assert "policy" in WORKLOAD[0].lower()


def test_percentile_uses_nearest_rank() -> None:
    assert percentile([0.1, 0.2, 0.3, 0.4], 0.50) == 0.2
    assert percentile([0.1, 0.2, 0.3, 0.4], 0.95) == 0.4
