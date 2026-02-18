"""Tests for ask endpoint and autonomous learning behavior."""

from pathlib import Path

import pytest

from app.config import settings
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
        output = settings.vault_path / body["learned_file_path"]
        assert output.exists()
    finally:
        settings.vault_path = original_vault
