"""LLM provider factory with deterministic mock as the default."""
from app.config import get_settings
from app.llm.mock import DeterministicMockLLM


def get_llm():
    """Return configured provider; Gemini remains an optional dependency."""
    provider = get_settings().llm_provider.lower()
    if provider == "mock":
        return DeterministicMockLLM()
    if provider == "gemini":
        from app.llm.gemini import GeminiLLM

        return GeminiLLM()
    raise ValueError("LLM_PROVIDER must be either 'mock' or 'gemini'")
