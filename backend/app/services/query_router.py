"""Query routing and transformation for agentic retrieval."""

import re
from dataclasses import dataclass


@dataclass(slots=True)
class QueryRouteDecision:
    """Routing decision for ask pipeline."""

    intent: str
    rewritten_query: str
    subqueries: list[str]
    min_score: float
    min_hits: int
    allow_web_fallback: bool


class QueryRouterService:
    """Classify intent and prepare retrieval strategy."""

    def decide(self, query: str) -> QueryRouteDecision:
        normalized = self._normalize_query(query)
        intent = self._classify_intent(normalized)
        subqueries = self._decompose_query(normalized)
        rewritten = self._rewrite_query(normalized)
        min_score = 0.52
        min_hits = 2
        allow_web_fallback = intent != "chat"
        if intent == "web_research":
            min_score = 0.62
            min_hits = 3
        return QueryRouteDecision(
            intent=intent,
            rewritten_query=rewritten,
            subqueries=subqueries or [rewritten],
            min_score=min_score,
            min_hits=min_hits,
            allow_web_fallback=allow_web_fallback,
        )

    def rewrite_for_retry(self, query: str, attempt: int) -> str:
        """Relax query across retries to increase recall."""
        cleaned = self._rewrite_query(query)
        if attempt <= 0:
            return cleaned
        tokens = re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", cleaned)
        if len(tokens) <= 2:
            return cleaned
        return " ".join(tokens[: max(2, len(tokens) - attempt)])

    def _normalize_query(self, query: str) -> str:
        return re.sub(r"\s+", " ", query).strip()

    def _classify_intent(self, query: str) -> str:
        lowered = query.lower()
        if not lowered:
            return "chat"
        chat_markers = ("hello", "hi", "你好", "嗨", "謝謝", "thanks")
        if any(token in lowered for token in chat_markers):
            return "chat"
        realtime_markers = (
            "today",
            "latest",
            "news",
            "current",
            "即時",
            "最新",
            "新聞",
        )
        if any(token in lowered for token in realtime_markers):
            return "web_research"
        return "vault_lookup"

    def _decompose_query(self, query: str) -> list[str]:
        separators = (" vs ", " versus ", "對比", "比較", "差異", " and ", " 與 ")
        lowered = query.lower()
        for sep in separators:
            if sep in lowered:
                parts = [part.strip() for part in re.split(re.escape(sep), query, flags=re.IGNORECASE)]
                return [self._rewrite_query(part) for part in parts if part.strip()]
        return []

    def _rewrite_query(self, query: str) -> str:
        tokens = re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", query)
        if not tokens:
            return query.strip()
        return " ".join(tokens)
