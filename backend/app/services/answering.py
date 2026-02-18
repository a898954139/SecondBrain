"""Ask service: local retrieval first, web fallback second, then learn."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ingestion import IngestionService
from app.services.search import HybridSearchService
from app.services.web_research import WebResearchService


class AnswerService:
    """Return traceable answers and optionally persist learned notes."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.search_service = HybridSearchService(db)
        self.ingestion_service = IngestionService(db)
        self.web_research_service = WebResearchService()

    async def ask(
        self,
        query: str,
        *,
        limit: int = 5,
        auto_learn: bool = True,
    ) -> dict[str, Any]:
        local = await self.search_service.search(query=query, limit=limit)
        local_confidence = float(local[0]["score"]) if local else 0.0
        needs_web = local_confidence < 0.52 or len(local) < 2

        sources: list[dict[str, Any]] = [
            {
                "source_type": "vault",
                "title": str(item["title"]),
                "url": None,
                "snippet": str(item.get("snippet") or ""),
                "score": float(item.get("score") or 0.0),
            }
            for item in local[:limit]
        ]
        web_sources: list[dict[str, str]] = []
        if needs_web:
            web_sources = await self.web_research_service.search(query, limit=limit)
            sources.extend(
                {
                    "source_type": "web",
                    "title": item["title"],
                    "url": item.get("url"),
                    "snippet": item.get("snippet"),
                    "score": None,
                }
                for item in web_sources
            )

        answer = self._compose_answer(query=query, local=local, web=web_sources)
        learned_note_id: int | None = None
        learned_file_path: str | None = None
        if web_sources and auto_learn:
            learned_note = await self.ingestion_service.create_from_web_research(
                query=query,
                answer=answer,
                sources=web_sources,
            )
            learned_note_id = learned_note.id
            learned_file_path = learned_note.file_path

        confidence = min(1.0, max(local_confidence, 0.58 if web_sources else 0.0))
        return {
            "query": query,
            "answer": answer,
            "used_web": bool(web_sources),
            "confidence": confidence,
            "sources": sources,
            "learned_note_id": learned_note_id,
            "learned_file_path": learned_file_path,
        }

    def _compose_answer(
        self,
        *,
        query: str,
        local: list[dict[str, Any]],
        web: list[dict[str, str]],
    ) -> str:
        lines = [f"Question: {query}", ""]
        if local:
            lines.append("From your vault:")
            for item in local[:3]:
                snippet = str(item.get("snippet") or "").strip().replace("\n", " ")
                lines.append(
                    f"- {item['title']} (score={float(item.get('score') or 0.0):.3f}): {snippet[:220]}"
                )
            lines.append("")
        if web:
            lines.append("From web research:")
            for item in web[:3]:
                snippet = str(item.get("snippet") or "").strip().replace("\n", " ")
                lines.append(f"- {item['title']}: {snippet[:220]}")
            lines.append("")
        if not local and not web:
            lines.append("No reliable sources found yet.")
        return "\n".join(lines).strip()
