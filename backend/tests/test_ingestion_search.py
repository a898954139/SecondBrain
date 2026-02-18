"""Tests for ingestion and hybrid search flow."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.mark.asyncio
async def test_ingest_file_and_search(async_client, tmp_path: Path):
    """File ingestion should index chunks and be searchable."""
    source = tmp_path / "hybrid-search.md"
    source.write_text(
        "# Runtime Errors\n\n"
        "NullReferenceException happens when an object is not initialized.\n\n"
        "Use guard clauses and null checks for safer code.",
        encoding="utf-8",
    )

    ingest = await async_client.post(
        "/api/v1/notes/from-file",
        json={"file_path": str(source)},
    )
    assert ingest.status_code == 201, ingest.text

    lexical = await async_client.get("/api/v1/search", params={"q": "NullReferenceException"})
    assert lexical.status_code == 200, lexical.text
    lexical_data = lexical.json()
    assert lexical_data["total"] >= 1
    assert "NullReferenceException" in (lexical_data["items"][0]["snippet"] or "")

    semantic = await async_client.get("/api/v1/search", params={"q": "null pointer check"})
    assert semantic.status_code == 200, semantic.text
    semantic_data = semantic.json()
    assert semantic_data["total"] >= 1


def test_ingest_missing_file_returns_404(client: TestClient):
    """Missing files should return 404."""
    response = client.post(
        "/api/v1/notes/from-file",
        json={"file_path": "/tmp/does-not-exist-note.md"},
    )
    assert response.status_code == 404
