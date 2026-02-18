"""LLM-backed reasoning and answer synthesis."""

import httpx

from app.config import settings
from app.services.prompts import format_synthesis_prompt


class ReasoningService:
    """Use local Ollama to synthesize responses with citation constraints."""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.ollama_model_agent

    async def synthesize_answer(
        self,
        *,
        query: str,
        sources: list[dict[str, str]],
    ) -> str | None:
        if not sources:
            return None
        prompt = format_synthesis_prompt(query=query, sources=sources)
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.1},
        }
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                response = await client.post(
                    f"{settings.ollama_host}/api/generate",
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except Exception:
            return None
        text = str(data.get("response") or "").strip()
        return text or None
