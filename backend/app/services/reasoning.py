"""LLM-backed reasoning and answer synthesis."""

import json

import httpx

from app.config import settings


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
        prompt = self._build_answer_prompt(query=query, sources=sources)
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

    def _build_answer_prompt(self, *, query: str, sources: list[dict[str, str]]) -> str:
        source_lines: list[str] = []
        for idx, src in enumerate(sources, start=1):
            source_lines.append(
                json.dumps(
                    {
                        "id": f"S{idx}",
                        "source_type": src.get("source_type", "unknown"),
                        "title": src.get("title", ""),
                        "url": src.get("url"),
                        "snippet": src.get("snippet", ""),
                    },
                    ensure_ascii=False,
                )
            )
        joined = "\n".join(source_lines)
        return (
            "You are a retrieval QA assistant. "
            "Answer only using the sources. If uncertain, say what is missing.\n"
            "Rules:\n"
            "1) Keep answer concise.\n"
            "2) Every claim should include citation like [S1].\n"
            "3) Do not fabricate facts.\n\n"
            f"Question:\n{query}\n\n"
            f"Sources:\n{joined}\n\n"
            "Return plain text answer."
        )
