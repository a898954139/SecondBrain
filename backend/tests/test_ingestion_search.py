"""Tests for ingestion and hybrid search flow."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import Note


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


@pytest.mark.asyncio
async def test_batch_ingest_files_from_folder(async_client, tmp_path: Path):
    """Batch file ingestion should expand folder paths and index files."""
    folder = tmp_path / "batch"
    folder.mkdir()
    (folder / "a.md").write_text("# A\n\nalpha", encoding="utf-8")
    (folder / "b.txt").write_text("bravo", encoding="utf-8")
    (folder / "c.json").write_text("{\"skip\":true}", encoding="utf-8")

    response = await async_client.post(
        "/api/v1/notes/from-file/batch",
        json={
            "file_paths": [],
            "folder_paths": [str(folder)],
            "recursive": True,
            "include_extensions": [".md", ".txt"],
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 2
    assert body["succeeded"] == 2
    assert body["failed"] == 0


def test_batch_ingest_files_requires_inputs(client: TestClient):
    """Batch file ingestion should reject empty file/folder inputs."""
    response = client.post(
        "/api/v1/notes/from-file/batch",
        json={"file_paths": [], "folder_paths": []},
    )
    assert response.status_code == 400


def test_batch_upload_files_multipart(client: TestClient):
    """Multipart upload batch should ingest text files and report per-item failures."""
    files = [
        ("files", ("a.md", b"# A\n\nfrom upload", "text/markdown")),
        ("files", ("empty.txt", b"", "text/plain")),
    ]
    response = client.post("/api/v1/notes/upload/batch", files=files)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 2
    assert body["succeeded"] == 1
    assert body["failed"] == 1


@pytest.mark.asyncio
async def test_batch_ingest_urls(async_client, db_session, monkeypatch):
    """Batch URL ingestion should return per-item statuses."""

    async def _fake_create_from_url(self, url: str):  # noqa: ARG001
        if "bad" in url:
            raise ValueError("mocked url failure")
        note = Note(
            title=f"title:{url}",
            file_path=f"inbox/{abs(hash(url))}.md",
            source_type="url",
            source_url=url,
            processing_status="completed",
        )
        db_session.add(note)
        await db_session.flush()
        return note

    monkeypatch.setattr(
        "app.services.ingestion.IngestionService.create_from_url",
        _fake_create_from_url,
    )

    response = await async_client.post(
        "/api/v1/notes/from-url/batch",
        json={"urls": ["https://example.com/good", "https://example.com/bad"]},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 2
    assert body["succeeded"] == 1
    assert body["failed"] == 1

    rows = (await db_session.execute(select(Note))).scalars().all()
    assert len(rows) == 1
