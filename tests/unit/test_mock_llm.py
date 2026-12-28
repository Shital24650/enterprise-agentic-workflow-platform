from app.llm.mock import DeterministicMockLLM


def test_mock_llm_is_deterministic_for_same_input() -> None:
    provider = DeterministicMockLLM()
    first = provider.generate("Where is the policy?", "Policy is stored in the portal.")
    second = provider.generate("Where is the policy?", "Policy is stored in the portal.")
    assert first == second


def test_mock_llm_refuses_to_invent_context() -> None:
    response = DeterministicMockLLM().generate("What is the leave policy?")
    assert "could not find supporting" in response.text
