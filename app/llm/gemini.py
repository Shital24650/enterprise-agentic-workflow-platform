"""Optional Gemini adapter; imported only when explicitly configured."""
from __future__ import annotations

from dataclasses import dataclass

from app.config import get_settings


@dataclass(frozen=True)
class GeminiResponse:
    text: str
    mode: str = "gemini"


class GeminiLLM:
    """Generate an answer with Gemini using only supplied retrieved context."""

    def __init__(self) -> None:
        settings = get_settings()
        if settings.gemini_api_key is None or not settings.gemini_api_key.get_secret_value():
            raise ValueError("GEMINI_API_KEY is required when LLM_PROVIDER=gemini")
        try:
            from google import genai
        except ImportError as exc:
            raise RuntimeError(
                'Install the optional Gemini extra with: pip install -e ".[gemini]"'
            ) from exc
        self.client = genai.Client(api_key=settings.gemini_api_key.get_secret_value())
        self.model = settings.gemini_model

    def generate(self, query: str, context: str = "") -> GeminiResponse:
        if not context.strip():
            return GeminiResponse(
                "I could not find supporting enterprise context for this request. "
                "Please refine the question or add relevant source documents."
            )
        prompt = (
            "Answer the user only from the evidence below. If the evidence does not "
            "answer the question, say so. Do not invent policies, records, or facts.\n\n"
            f"Evidence:\n{context[:12000]}\n\nQuestion: {query}"
        )
        response = self.client.models.generate_content(model=self.model, contents=prompt)
        answer = response.text or "The model returned no text."
        return GeminiResponse(answer)
