"""Information-retrieval metrics for a labeled golden dataset."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from typing import Any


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


def evaluate_retriever(
    retriever: Callable[[str, int], Sequence[dict[str, Any]]],
    cases: Sequence[dict[str, str]],
    *,
    top_k: int = 4,
) -> dict[str, float | int]:
    """Evaluate a retriever against one or more expected source IDs per query."""
    if not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20")
    evaluated: list[dict[str, list[str]]] = []
    for case in cases:
        results = retriever(case["query"], top_k)
        evaluated.append(
            {
                "retrieved_ids": [str(item["id"]) for item in results],
                "relevant_ids": [case["expected_source"]],
            }
        )
    metrics = mean_retrieval_metrics(evaluated)
    return {"queries": len(cases), **metrics}
