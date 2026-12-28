"""Deterministic, offline response provider used by default."""
from dataclasses import dataclass


@dataclass(frozen=True)
class MockResponse:
    text: str
    mode: str = "deterministic_mock"


class DeterministicMockLLM:
    """Small rule-based provider; it does not claim to be a generative model."""

    def generate(self, query: str, context: str = "") -> MockResponse:
        normalized = query.strip()
        if not normalized:
            return MockResponse("Please provide a question.")
        if not context.strip():
            return MockResponse(
                "I could not find supporting enterprise context for this request. "
                "Please refine the question or add relevant source documents."
            )
        return MockResponse(
            "Grounded response (deterministic mock): "
            f"Your request was '{normalized}'. Relevant evidence: {context[:1200]}"
        )
