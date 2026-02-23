"""Ask service: local retrieval first, web fallback second, then learn."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ingestion import IngestionService
from app.services.query_router import (
    QueryRouteDecision,
    QueryRouteDiagnostics,
    QueryRouterService,
)
from app.services.reasoning import ReasoningService
from app.services.search import HybridSearchService
from app.services.web_research import WebResearchService


class AnswerService:
    """Return traceable answers and optionally persist learned notes."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.router = QueryRouterService()
        self.reasoning_service = ReasoningService()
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
        decision, route_diag = await self.router.decide(query)
        if decision.intent == "chat":
            return {
                "query": query,
                "answer": "I can help with your notes. Ask a topic question and I will search your vault first.",
                "used_web": False,
                "confidence": 0.9,
                "sources": [],
                "learned_note_id": None,
                "learned_file_path": None,
                "intent": decision.intent,
                "rewritten_query": decision.rewritten_query,
                "subqueries": decision.subqueries,
                "retry_count": 0,
                "route_used_llm": route_diag.route_used_llm,
                "judge_used_llm_count": route_diag.judge_used_llm_count,
                "synthesis_used_llm": False,
                "decision_reason": "Intent classified as chat; retrieval pipeline skipped.",
            }

        local, retry_count, route_diag = await self._retrieve_with_self_rag(
            decision=decision,
            route_diag=route_diag,
            limit=limit,
            max_retries=2,
        )
        local_confidence = float(local[0]["score"]) if local else 0.0
        force_web_research = (
            decision.intent == "web_research"
            and (local_confidence < max(decision.min_score, 0.65) or len(local) < decision.min_hits)
        )
        needs_web = force_web_research or (
            (
                local_confidence < decision.min_score
                or len(local) < decision.min_hits
            )
            and decision.allow_web_fallback
        )
        decision_reason = self._build_decision_reason(
            decision_intent=decision.intent,
            local_confidence=local_confidence,
            local_hits=len(local),
            min_score=decision.min_score,
            min_hits=decision.min_hits,
            needs_web=needs_web,
            force_web_research=force_web_research,
        )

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

        synthesized = await self.reasoning_service.synthesize_answer(
            query=query,
            sources=[
                {
                    "source_type": str(item["source_type"]),
                    "title": str(item["title"]),
                    "url": str(item.get("url") or ""),
                    "snippet": str(item.get("snippet") or ""),
                }
                for item in sources
            ],
        )
        answer = synthesized or self._compose_answer(query=query, local=local, web=web_sources)
        synthesis_used_llm = synthesized is not None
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
            "intent": decision.intent,
            "rewritten_query": decision.rewritten_query,
            "subqueries": decision.subqueries,
            "retry_count": retry_count,
            "route_used_llm": route_diag.route_used_llm,
            "judge_used_llm_count": route_diag.judge_used_llm_count,
            "synthesis_used_llm": synthesis_used_llm,
            "decision_reason": decision_reason,
        }

    async def _retrieve_with_self_rag(
        self,
        *,
        decision: QueryRouteDecision,
        route_diag: QueryRouteDiagnostics,
        limit: int,
        max_retries: int,
    ) -> tuple[list[dict[str, Any]], int, QueryRouteDiagnostics]:
        merged: dict[int, dict[str, Any]] = {}
        total_retry_count = 0
        for subquery in decision.subqueries:
            local_hits, retries_used, route_diag = await self._search_with_retry(
                base_query=subquery,
                limit=limit,
                min_score=decision.min_score,
                min_hits=decision.min_hits,
                max_retries=max_retries,
                route_diag=route_diag,
                force_llm_judge=decision.intent == "web_research",
            )
            total_retry_count += retries_used
            for row in local_hits:
                row_id = int(row["id"])
                existing = merged.get(row_id)
                if existing is None or float(row.get("score") or 0.0) > float(
                    existing.get("score") or 0.0
                ):
                    merged[row_id] = row
        ranked = sorted(merged.values(), key=lambda x: float(x.get("score") or 0.0), reverse=True)
        return ranked[:limit], total_retry_count, route_diag

    async def _search_with_retry(
        self,
        *,
        base_query: str,
        limit: int,
        min_score: float,
        min_hits: int,
        max_retries: int,
        route_diag: QueryRouteDiagnostics,
        force_llm_judge: bool,
    ) -> tuple[list[dict[str, Any]], int, QueryRouteDiagnostics]:
        best: list[dict[str, Any]] = []
        retries_used = 0
        for attempt in range(max_retries + 1):
            query = self.router.rewrite_for_retry(base_query, attempt)
            results = await self.search_service.search(query=query, limit=limit)
            is_good, judge_used_llm = await self.router.judge_retrieval(
                user_query=base_query,
                attempt_query=query,
                results=results,
                min_score=min_score,
                min_hits=min_hits,
                force_llm_judge=force_llm_judge,
            )
            if judge_used_llm:
                route_diag.judge_used_llm_count += 1
            else:
                route_diag.judge_used_fallback_count += 1
            if is_good:
                return results, retries_used, route_diag
            if len(results) > len(best):
                best = results
            elif results and best:
                if float(results[0].get("score") or 0.0) > float(best[0].get("score") or 0.0):
                    best = results
            if attempt < max_retries:
                retries_used += 1
        return best, retries_used, route_diag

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

    def _build_decision_reason(
        self,
        *,
        decision_intent: str,
        local_confidence: float,
        local_hits: int,
        min_score: float,
        min_hits: int,
        needs_web: bool,
        force_web_research: bool,
    ) -> str:
        status = "web_fallback" if needs_web else "local_only"
        force_note = "forced_web_research_intent" if force_web_research else "normal_policy"
        return (
            f"intent={decision_intent}; policy={force_note}; outcome={status}; "
            f"local_confidence={local_confidence:.3f} (threshold={min_score:.3f}); "
            f"local_hits={local_hits} (min_hits={min_hits})."
        )
