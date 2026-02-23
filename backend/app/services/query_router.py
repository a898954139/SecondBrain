"""Query routing and transformation for agentic retrieval."""

import json
import re
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import settings
from app.services.prompts import format_judge_prompt, format_route_prompt


@dataclass(slots=True)
class QueryRouteDecision:
    """Routing decision for ask pipeline."""

    intent: str
    rewritten_query: str
    subqueries: list[str]
    min_score: float
    min_hits: int
    allow_web_fallback: bool


@dataclass(slots=True)
class QueryRouteDiagnostics:
    """Diagnostics for route and judge decisions."""

    route_used_llm: bool
    route_used_fallback: bool
    judge_used_llm_count: int
    judge_used_fallback_count: int


class QueryRouterService:
    """Classify intent and prepare retrieval strategy."""

    def __init__(
        self,
        router_model_name: str | None = None,
        judge_model_name: str | None = None,
    ):
        self.router_model_name = router_model_name or settings.ollama_model_router
        self.judge_model_name = judge_model_name or settings.ollama_model_judge

    async def decide(self, query: str) -> tuple[QueryRouteDecision, QueryRouteDiagnostics]:
        normalized = self._normalize_query(query)
        if self._classify_intent(normalized) == "chat":
            diagnostics = QueryRouteDiagnostics(
                route_used_llm=False,
                route_used_fallback=True,
                judge_used_llm_count=0,
                judge_used_fallback_count=0,
            )
            return self._decide_with_heuristics(normalized), diagnostics
        llm_decision = await self._decide_with_llm(normalized)
        diagnostics = QueryRouteDiagnostics(
            route_used_llm=llm_decision is not None,
            route_used_fallback=llm_decision is None,
            judge_used_llm_count=0,
            judge_used_fallback_count=0,
        )
        if llm_decision is not None:
            return llm_decision, diagnostics
        return self._decide_with_heuristics(normalized), diagnostics

    async def judge_retrieval(
        self,
        *,
        user_query: str,
        attempt_query: str,
        results: list[dict[str, Any]],
        min_score: float,
        min_hits: int,
        force_llm_judge: bool = False,
    ) -> tuple[bool, bool]:
        if not results:
            return False, False
        # Fast-path pass avoids unnecessary LLM calls.
        top_score = float(results[0].get("score") or 0.0)
        heuristic_pass = top_score >= min_score and len(results) >= min_hits
        if heuristic_pass and not force_llm_judge:
            return True, False
        llm_judgement = await self._judge_with_llm(
            user_query=user_query,
            attempt_query=attempt_query,
            results=results[:3],
        )
        if llm_judgement is None:
            return heuristic_pass, False
        return bool(llm_judgement.get("is_relevant", False)), True

    def _decide_with_heuristics(self, normalized: str) -> QueryRouteDecision:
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

    async def _decide_with_llm(self, query: str) -> QueryRouteDecision | None:
        prompt = format_route_prompt(query)
        data = await self._call_ollama_json(prompt, model_name=self.router_model_name)
        if not data:
            return None
        intent_raw = str(data.get("intent") or "").strip().lower()
        intent = intent_raw if intent_raw in {"chat", "vault_lookup", "web_research"} else "vault_lookup"
        rewritten_query = str(data.get("rewritten_query") or "").strip() or self._rewrite_query(query)
        subqueries_raw = data.get("subqueries")
        subqueries: list[str] = []
        if isinstance(subqueries_raw, list):
            for item in subqueries_raw:
                text = str(item).strip()
                if text:
                    subqueries.append(text)
        min_score = self._clamp_float(data.get("min_score"), default=0.52, low=0.2, high=0.95)
        min_hits = self._clamp_int(data.get("min_hits"), default=2, low=1, high=10)
        allow_web_fallback = bool(data.get("allow_web_fallback", intent != "chat"))
        return QueryRouteDecision(
            intent=intent,
            rewritten_query=rewritten_query,
            subqueries=subqueries or [rewritten_query],
            min_score=min_score,
            min_hits=min_hits,
            allow_web_fallback=allow_web_fallback,
        )

    async def _judge_with_llm(
        self,
        *,
        user_query: str,
        attempt_query: str,
        results: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        prompt = self._build_judge_prompt(
            user_query=user_query,
            attempt_query=attempt_query,
            results=results,
        )
        data = await self._call_ollama_json(
            prompt,
            model_name=self.judge_model_name,
        )
        if not data:
            return None
        return data

    async def _call_ollama_json(
        self,
        prompt: str,
        *,
        model_name: str | None = None,
    ) -> dict[str, Any] | None:
        payload = {
            "model": model_name or self.router_model_name,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.0},
        }
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(
                    f"{settings.ollama_host}/api/generate",
                    json=payload,
                )
                response.raise_for_status()
                body = response.json()
        except Exception:
            return None
        raw = str(body.get("response") or "").strip()
        if not raw:
            return None
        parsed = self._parse_json_from_text(raw)
        if isinstance(parsed, dict):
            return parsed
        return None

    def _parse_json_from_text(self, text: str) -> dict[str, Any] | None:
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
        except Exception:
            return None
        if isinstance(data, dict):
            return data
        return None

    def _build_judge_prompt(
        self,
        *,
        user_query: str,
        attempt_query: str,
        results: list[dict[str, Any]],
    ) -> str:
        return format_judge_prompt(
            user_query=user_query,
            attempt_query=attempt_query,
            results=results,
        )

    def _clamp_float(self, value: Any, *, default: float, low: float, high: float) -> float:
        try:
            number = float(value)
        except Exception:
            return default
        return max(low, min(high, number))

    def _clamp_int(self, value: Any, *, default: int, low: int, high: int) -> int:
        try:
            number = int(value)
        except Exception:
            return default
        return max(low, min(high, number))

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
