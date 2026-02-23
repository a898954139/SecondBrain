"""Golden query regression tests for ask behavior."""

import pytest

from app.services.answering import AnswerService
from app.services.query_router import QueryRouterService
from app.services.reasoning import ReasoningService
from app.services.search import HybridSearchService
from app.services.web_research import WebResearchService


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("query", "expect_intent", "expect_used_web"),
    [
        ("hello", "chat", False),
        ("latest sqlite news today", "web_research", True),
        ("how can i use fts5", "vault_lookup", True),
        ("what is bm25", "vault_lookup", False),
    ],
)
async def test_golden_queries(
    query: str,
    expect_intent: str,
    expect_used_web: bool,
    monkeypatch,
    db_session,
):
    async def fake_router_json(
        self, prompt: str, *, model_name: str | None = None
    ):  # noqa: ARG001
        return None

    async def fake_hybrid_search(self, query: str, limit: int = 10):  # noqa: ARG001
        lowered = query.lower()
        if "bm25" in lowered:
            return [
                {
                    "id": 7,
                    "title": "BM25 Notes",
                    "file_path": "inbox/bm25.md",
                    "summary": None,
                    "tags": [],
                    "score": 0.82,
                    "snippet": "BM25 is a ranking function used by search engines.",
                },
                {
                    "id": 8,
                    "title": "Relevance",
                    "file_path": "inbox/relevance.md",
                    "summary": None,
                    "tags": [],
                    "score": 0.78,
                    "snippet": "Ranking and relevance scoring basics.",
                },
            ]
        return []

    async def fake_web_search(self, q: str, limit: int = 5):  # noqa: ARG001
        return [
            {
                "title": "SQLite FTS5",
                "url": "https://www.sqlite.org/fts5.html",
                "snippet": "FTS5 usage and syntax reference.",
                "markdown": "FTS5 usage reference.",
            }
        ]

    async def fake_synthesize(self, *, query: str, sources: list[dict[str, str]]):  # noqa: ARG001
        return None

    monkeypatch.setattr(QueryRouterService, "_call_ollama_json", fake_router_json)
    monkeypatch.setattr(HybridSearchService, "search", fake_hybrid_search)
    monkeypatch.setattr(WebResearchService, "search", fake_web_search)
    monkeypatch.setattr(ReasoningService, "synthesize_answer", fake_synthesize)

    service = AnswerService(db_session)
    result = await service.ask(query=query, limit=5, auto_learn=False)
    assert result["intent"] == expect_intent
    assert result["used_web"] is expect_used_web
    assert "decision_reason" in result and result["decision_reason"]
