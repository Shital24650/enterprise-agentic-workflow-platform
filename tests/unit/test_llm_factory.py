"""Provider selection tests; no network calls or API keys are used."""
import pytest

from app.config import get_settings
from app.llm.factory import get_llm
from app.llm.mock import DeterministicMockLLM


def test_default_provider_is_deterministic_mock() -> None:
    assert isinstance(get_llm(), DeterministicMockLLM)


def test_unknown_provider_is_rejected(monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "llm_provider", "unknown")
    with pytest.raises(ValueError, match="LLM_PROVIDER"):
        get_llm()
