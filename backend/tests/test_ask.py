"""Tests for ask endpoint and autonomous learning behavior."""

from pathlib import Path

import pytest

from app.config import settings
from app.services.query_router import QueryRouterService
from app.services.reasoning import ReasoningService
from app.services.search import HybridSearchService
from app.services.web_research import WebResearchService


@pytest.mark.asyncio
async def test_ask_web_fallback_and_learning(async_client, tmp_path: Path, monkeypatch):
    """Ask should fallback to web and persist learned note when local confidence is low."""

    async def fake_search(self, query: str, limit: int = 5):  # noqa: ARG001
        return [
            {
                "title": "SQLite FTS5",
                "url": "https://www.sqlite.org/fts5.html",
                "snippet": "FTS5 is an SQLite virtual table module.",
            }
        ]

    monkeypatch.setattr(WebResearchService, "search", fake_search)
    async def fake_router_json(
        self, prompt: str, *, model_name: str | None = None
    ):  # noqa: ARG001
        return None

    monkeypatch.setattr(QueryRouterService, "_call_ollama_json", fake_router_json)
    async def fake_synthesize(self, *, query: str, sources: list[dict[str, str]]):  # noqa: ARG001
        return "FTS5 is SQLite full-text search [S1]."

    monkeypatch.setattr(ReasoningService, "synthesize_answer", fake_synthesize)
    original_vault = settings.vault_path
    settings.vault_path = tmp_path / "vault"
    try:
        resp = await async_client.post(
            "/api/v1/ask",
            json={
                "query": "FTS5 是什麼",
                "limit": 5,
                "auto_learn": True,
            },
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["used_web"] is True
        assert body["learned_note_id"] is not None
        assert body["learned_file_path"].startswith("learning/")
        assert any(source["source_type"] == "web" for source in body["sources"])
        assert body["intent"] == "vault_lookup"
        assert body["rewritten_query"]
        assert "route_used_llm" in body
        assert "judge_used_llm_count" in body
        assert "synthesis_used_llm" in body
        output = settings.vault_path / body["learned_file_path"]
        assert output.exists()
    finally:
        settings.vault_path = original_vault


@pytest.mark.asyncio
async def test_ask_self_rag_retry_stops_after_good_recall(async_client, monkeypatch):
    """Ask should retry retrieval when first pass quality is low."""
    calls: list[str] = []

    async def fake_hybrid_search(self, query: str, limit: int = 10):  # noqa: ARG001
        calls.append(query)
        if len(calls) == 1:
            return []
        return [
            {
                "id": 99,
                "title": "FTS5 Notes",
                "file_path": "inbox/fts5.md",
                "summary": None,
                "tags": [],
                "score": 0.79,
                "snippet": "FTS5 tokenizer notes",
            },
            {
                "id": 100,
                "title": "BM25 Notes",
                "file_path": "inbox/bm25.md",
                "summary": None,
                "tags": [],
                "score": 0.74,
                "snippet": "BM25 ranking notes",
            },
        ]

    async def fake_web_search(self, query: str, limit: int = 5):  # noqa: ARG001
        return []

    monkeypatch.setattr(HybridSearchService, "search", fake_hybrid_search)
    monkeypatch.setattr(WebResearchService, "search", fake_web_search)
    async def fake_router_json(
        self, prompt: str, *, model_name: str | None = None
    ):  # noqa: ARG001
        return None

    monkeypatch.setattr(QueryRouterService, "_call_ollama_json", fake_router_json)
    async def fake_synthesize(self, *, query: str, sources: list[dict[str, str]]):  # noqa: ARG001
        return None

    monkeypatch.setattr(ReasoningService, "synthesize_answer", fake_synthesize)

    resp = await async_client.post(
        "/api/v1/ask",
        json={"query": "FTS5 tokenizer", "limit": 5, "auto_learn": False},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["used_web"] is False
    assert body["confidence"] >= 0.74
    assert len(calls) >= 2
    assert body["retry_count"] >= 1


@pytest.mark.asyncio
async def test_ask_chat_intent_short_circuit(async_client, monkeypatch):
    """Chat intent should not run retrieval pipeline."""
    async def fake_router_json(
        self, prompt: str, *, model_name: str | None = None
    ):  # noqa: ARG001
        return None

    monkeypatch.setattr(QueryRouterService, "_call_ollama_json", fake_router_json)
    resp = await async_client.post(
        "/api/v1/ask",
        json={"query": "hello", "limit": 5, "auto_learn": False},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["intent"] == "chat"
    assert body["sources"] == []
