"""Information-retrieval metrics for a labeled golden dataset."""
from __future__ import annotations

from collections.abc import Iterable


def retrieval_precision_recall(
    retrieved_ids: Iterable[str], relevant_ids: Iterable[str]
) -> dict[str, float]:
    """Compute set-based precision and recall; empty denominators score zero."""
    retrieved = set(retrieved_ids)
    relevant = set(relevant_ids)
    hits = len(retrieved & relevant)
    precision = hits / len(retrieved) if retrieved else 0.0
    recall = hits / len(relevant) if relevant else 0.0
    return {"precision": precision, "recall": recall}


def mean_retrieval_metrics(
    cases: Iterable[dict[str, list[str]]],
) -> dict[str, float]:
    """Macro-average precision and recall over per-query expected IDs."""
    values = [
        retrieval_precision_recall(case["retrieved_ids"], case["relevant_ids"])
        for case in cases
    ]
    if not values:
        return {"precision": 0.0, "recall": 0.0}
    return {
        "precision": sum(item["precision"] for item in values) / len(values),
        "recall": sum(item["recall"] for item in values) / len(values),
    }
