"""Unit tests for deterministic load-test calculations and reporting."""
from app.loadtest import WORKLOAD, percentile, run_load_test


def test_workload_is_fixed_and_synthetic() -> None:
    assert len(WORKLOAD) == 4
    assert "policy" in WORKLOAD[0].lower()


def test_percentile_uses_nearest_rank() -> None:
    assert percentile([0.1, 0.2, 0.3, 0.4], 0.50) == 0.2
    assert percentile([0.1, 0.2, 0.3, 0.4], 0.95) == 0.4


def test_load_test_rejects_invalid_configuration() -> None:
    import pytest

    with pytest.raises(ValueError):
        run_load_test("http://localhost", "token", requests=0)
    with pytest.raises(ValueError):
        run_load_test("http://localhost", "token", duration_seconds=0)


def test_load_test_reports_errors_and_environment(monkeypatch) -> None:
    import app.loadtest as loadtest

    monkeypatch.setattr(
        loadtest,
        "request_once",
        lambda *args: (0.01, 0, "timeout"),
    )
    report = run_load_test("http://localhost", "token", requests=2, concurrency=1, warmup=0)
    assert report["requests"] == 2
    assert report["failure_count"] == 2
    assert report["timeout_count"] == 2
    assert report["failure_rate"] == 1.0
    assert "python" in report["environment"]
