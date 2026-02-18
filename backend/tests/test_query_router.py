"""Tests for query routing and transformation."""

from app.services.query_router import QueryRouterService


def test_router_classifies_web_research():
    router = QueryRouterService()
    decision = router.decide("latest AI news today")
    assert decision.intent == "web_research"
    assert decision.allow_web_fallback is True


def test_router_decomposes_comparison():
    router = QueryRouterService()
    decision = router.decide("compare SQLite FTS5 and Tantivy")
    assert len(decision.subqueries) == 2
    assert "SQLite FTS5" in decision.subqueries[0]
    assert "Tantivy" in decision.subqueries[1]


def test_router_retry_rewrites_to_broader_query():
    router = QueryRouterService()
    base = "sqlite fts5 tokenizer unicode61 ranking tips"
    first = router.rewrite_for_retry(base, attempt=0)
    second = router.rewrite_for_retry(base, attempt=1)
    assert len(second.split()) < len(first.split())
