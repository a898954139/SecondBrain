"""Tests for query routing and transformation."""

import pytest

from app.services.query_router import QueryRouterService


@pytest.mark.asyncio
async def test_router_uses_llm_decision_when_available(monkeypatch):
    router = QueryRouterService()

    async def fake_call(_prompt: str, *, model_name: str | None = None):  # noqa: ARG001
        return {
            "intent": "web_research",
            "rewritten_query": "latest ai news",
            "subqueries": ["latest ai news"],
            "min_score": 0.7,
            "min_hits": 3,
            "allow_web_fallback": True,
        }

    monkeypatch.setattr(router, "_call_ollama_json", fake_call)
    decision, diagnostics = await router.decide("latest AI news today")
    assert decision.intent == "web_research"
    assert decision.rewritten_query == "latest ai news"
    assert decision.min_hits == 3
    assert diagnostics.route_used_llm is True


@pytest.mark.asyncio
async def test_router_falls_back_to_heuristic_when_llm_unavailable(monkeypatch):
    router = QueryRouterService()

    async def fake_call(_prompt: str, *, model_name: str | None = None):  # noqa: ARG001
        return None

    monkeypatch.setattr(router, "_call_ollama_json", fake_call)
    decision, diagnostics = await router.decide("compare SQLite FTS5 and Tantivy")
    assert decision.intent == "vault_lookup"
    assert len(decision.subqueries) == 2
    assert "SQLite FTS5" in decision.subqueries[0]
    assert "Tantivy" in decision.subqueries[1]
    assert diagnostics.route_used_fallback is True


@pytest.mark.asyncio
async def test_router_judge_retrieval_uses_llm_result(monkeypatch):
    router = QueryRouterService()

    async def fake_call(_prompt: str, *, model_name: str | None = None):  # noqa: ARG001
        return {"is_relevant": True, "reason": "Matched topic"}

    monkeypatch.setattr(router, "_call_ollama_json", fake_call)
    verdict, used_llm = await router.judge_retrieval(
        user_query="FTS5 tokenizer",
        attempt_query="FTS5 tokenizer",
        results=[
            {
                "title": "Low score note",
                "snippet": "about FTS5 tokenizer",
                "score": 0.2,
            }
        ],
        min_score=0.6,
        min_hits=2,
    )
    assert verdict is True
    assert used_llm is True


def test_router_retry_rewrites_to_broader_query():
    router = QueryRouterService()
    base = "sqlite fts5 tokenizer unicode61 ranking tips"
    first = router.rewrite_for_retry(base, attempt=0)
    second = router.rewrite_for_retry(base, attempt=1)
    assert len(second.split()) < len(first.split())
