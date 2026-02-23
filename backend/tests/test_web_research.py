"""Tests for web research crawling and fallback behavior."""

from types import SimpleNamespace

import pytest

import app.services.web_research as web_research_module
from app.services.web_research import WebResearchService


class _FakeResponse:
    def __init__(self, *, json_body=None, text: str = ""):
        self._json_body = json_body or {}
        self.text = text

    def raise_for_status(self):
        return None

    def json(self):
        return self._json_body


class _FakeAsyncClient:
    def __init__(self, *, json_body=None, text: str = ""):
        self._json_body = json_body
        self._text = text

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, _url: str):
        return _FakeResponse(json_body=self._json_body, text=self._text)


@pytest.mark.asyncio
async def test_search_returns_empty_on_blank_query():
    service = WebResearchService()
    assert await service.search("   ", limit=5) == []


@pytest.mark.asyncio
async def test_search_dedupes_and_uses_instant_api(monkeypatch):
    payload = {
        "Heading": "SQLite FTS5",
        "AbstractText": "FTS5 is SQLite full-text search.",
        "AbstractURL": "https://www.sqlite.org/fts5.html",
        "RelatedTopics": [
            {"Text": "SQLite FTS5 - docs", "FirstURL": "https://www.sqlite.org/fts5.html"},
            {"Text": "SQLite Tutorial - intro", "FirstURL": "https://www.sqlitetutorial.net"},
        ],
    }
    monkeypatch.setattr(
        web_research_module.httpx,
        "AsyncClient",
        lambda **kwargs: _FakeAsyncClient(json_body=payload),  # noqa: ARG005
    )

    async def passthrough(self, sources):
        return sources

    monkeypatch.setattr(WebResearchService, "_enrich_with_crawled_markdown", passthrough)
    service = WebResearchService()
    results = await service.search("what is fts5", limit=5)
    assert len(results) == 2
    assert results[0]["url"] == "https://www.sqlite.org/fts5.html"


@pytest.mark.asyncio
async def test_search_fts5_fallback_when_search_empty(monkeypatch):
    monkeypatch.setattr(
        web_research_module.httpx,
        "AsyncClient",
        lambda **kwargs: _FakeAsyncClient(json_body={}),  # noqa: ARG005
    )

    async def empty_html(self, query: str, limit: int):  # noqa: ARG001
        return []

    async def passthrough(self, sources):
        return sources

    monkeypatch.setattr(WebResearchService, "_search_via_duckduckgo_html", empty_html)
    monkeypatch.setattr(WebResearchService, "_enrich_with_crawled_markdown", passthrough)
    service = WebResearchService()
    results = await service.search("how to use fts5", limit=3)
    assert len(results) == 1
    assert results[0]["url"] == "https://www.sqlite.org/fts5.html"


@pytest.mark.asyncio
async def test_search_via_duckduckgo_html_parses_links(monkeypatch):
    html = """
    <html><body>
      <a class="result__a" href="https://duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.sqlite.org%2Ffts5.html">SQLite FTS5</a>
      <a class="result__a" href="https://example.com/post">Example</a>
    </body></html>
    """
    monkeypatch.setattr(
        web_research_module.httpx,
        "AsyncClient",
        lambda **kwargs: _FakeAsyncClient(text=html),  # noqa: ARG005
    )
    service = WebResearchService()
    results = await service._search_via_duckduckgo_html("fts5", limit=5)
    assert len(results) == 2
    assert results[0]["url"] == "https://www.sqlite.org/fts5.html"


@pytest.mark.asyncio
async def test_enrich_with_crawled_markdown(monkeypatch):
    class FakeCrawler:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(web_research_module, "AsyncWebCrawler", FakeCrawler)

    async def fake_crawl(self, crawler, url: str):  # noqa: ARG001
        return "# title\n\nFTS5 is an SQLite virtual table module for full-text search."

    service = WebResearchService()
    monkeypatch.setattr(WebResearchService, "_crawl_markdown", fake_crawl)
    enriched = await service._enrich_with_crawled_markdown(
        [{"title": "SQLite FTS5", "url": "https://www.sqlite.org/fts5.html", "snippet": "old"}]
    )
    assert len(enriched) == 1
    assert enriched[0]["snippet"].startswith("FTS5 is an SQLite")
    assert "markdown" in enriched[0]


@pytest.mark.asyncio
async def test_crawl_markdown_dict_path(monkeypatch):
    class FakeCrawler:
        async def arun(self, url: str):  # noqa: ARG002
            inner = SimpleNamespace(
                success=True,
                markdown={"raw_markdown": "raw markdown body"},
            )
            return SimpleNamespace(_results=[inner])

    service = WebResearchService()
    markdown = await service._crawl_markdown(FakeCrawler(), "https://example.com")
    assert markdown == "raw markdown body"


def test_filter_markdown_for_query_selects_relevant_blocks():
    service = WebResearchService()
    markdown = (
        "# Intro\n\n"
        "This paragraph is generic and unrelated.\n\n"
        "To use FTS5 you can create a virtual table with CREATE VIRTUAL TABLE ... USING fts5.\n\n"
        "Another unrelated block."
    )
    filtered = service._filter_markdown_for_query(markdown=markdown, query="how to use fts5")
    assert "CREATE VIRTUAL TABLE" in filtered
    assert "unrelated block" not in filtered


def test_filter_markdown_for_query_fallback_to_original_when_no_match():
    service = WebResearchService()
    markdown = "Alpha block.\n\nBeta block."
    filtered = service._filter_markdown_for_query(markdown=markdown, query="gamma delta")
    assert filtered == markdown
