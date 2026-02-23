"""Service-level tests for chunking, ingestion, embedding, and retrieval."""

import json
from pathlib import Path

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Note, NoteChunk, NoteChunkEmbedding
from app.services.chunker import split_markdown_semantic
from app.services.embedding import EmbeddingService, cosine_similarity
from app.services.ingestion import (
    IngestionService,
    _derive_title_from_url,
    _normalize_source_url,
    _safe_note_filename,
    _strip_html_to_text,
)
from app.services.search import HybridSearchService


def test_chunker_empty_and_large_paragraph():
    """Chunker should handle empty and oversized text safely."""
    assert split_markdown_semantic("") == []
    text = "A" * 2500
    chunks = split_markdown_semantic(text, max_chars=500, overlap_chars=50)
    assert len(chunks) > 1
    assert chunks[0].token_count >= 1


def test_embedding_fallback_and_cosine():
    """Fallback embedding path should be deterministic and normalized."""
    service = EmbeddingService(dimensions=64)
    vec1 = service._embed_fallback("null safety guard clause")
    vec2 = service._embed_fallback("null safety guard clause")
    assert len(vec1) == 64
    assert vec1 == vec2
    assert cosine_similarity(vec1, vec2) == pytest.approx(1.0, rel=1e-5)


def test_strip_html_to_text():
    """HTML cleanup should remove basic tags."""
    cleaned = _strip_html_to_text("<h1>Title</h1><p>Hello&nbsp;World</p>")
    assert "Title" in cleaned
    assert "Hello" in cleaned
    assert "<h1>" not in cleaned


def test_url_normalization_and_filename_sanitization():
    url = (
        "https://sqlite.ac.cn/fts5.html#:~:text=FTS5%20%E6%98%AF%E4%B8%80%E4%B8%AASQLite"
    )
    normalized = _normalize_source_url(url)
    assert normalized == "https://sqlite.ac.cn/fts5.html"

    title = _derive_title_from_url(normalized)
    assert title == "fts5"

    safe = _safe_note_filename("fts5.html#:~:text=hello world")
    assert safe == "fts5.htmltexthello_world"


def test_prepare_fts_query_tokenization():
    """FTS query should support mixed language tokens and ignore symbols."""
    service = HybridSearchService(db=None)  # type: ignore[arg-type]
    parsed = service._prepare_fts_query('unicode61 分詞器 100 #tokenizer "abc"')
    assert '"unicode61"' in parsed
    assert '"分詞器"' in parsed
    assert '"100"' in parsed
    assert "OR" in parsed


@pytest.mark.asyncio
async def test_ingestion_incremental_skip(db_session: AsyncSession, tmp_path: Path):
    """Second ingestion with same content should skip re-index."""
    path = tmp_path / "idempotent.md"
    path.write_text("# Intro\n\nsame content forever", encoding="utf-8")

    service = IngestionService(db_session)
    note1 = await service.create_from_file(str(path))
    await db_session.flush()
    chunk_count_1 = await db_session.scalar(
        select(func.count()).select_from(NoteChunk).where(NoteChunk.note_id == note1.id)
    )
    assert chunk_count_1 and chunk_count_1 > 0

    note2 = await service.create_from_file(str(path))
    await db_session.flush()
    chunk_count_2 = await db_session.scalar(
        select(func.count()).select_from(NoteChunk).where(NoteChunk.note_id == note2.id)
    )
    assert note1.id == note2.id
    assert chunk_count_1 == chunk_count_2


@pytest.mark.asyncio
async def test_ingestion_writes_markdown_to_vault(db_session: AsyncSession, tmp_path: Path):
    """Ingestion should persist a markdown note into configured vault path."""
    original_vault = settings.vault_path
    settings.vault_path = tmp_path / "vault"
    source = tmp_path / "source-note.md"
    source.write_text("# FTS5\n\nSQLite full-text search", encoding="utf-8")

    try:
        service = IngestionService(db_session)
        note = await service.create_from_file(str(source))
        await db_session.flush()

        saved = settings.vault_path / note.file_path
        assert saved.exists()
        content = saved.read_text(encoding="utf-8")
        assert "source_type: \"file\"" in content
        assert "# source-note" in content
    finally:
        settings.vault_path = original_vault


@pytest.mark.asyncio
async def test_hybrid_search_service(db_session: AsyncSession):
    """Hybrid search should return ranked note hits."""
    note = Note(title="Runtime", file_path="inbox/runtime.md", processing_status="completed")
    db_session.add(note)
    await db_session.flush()

    chunk = NoteChunk(
        note_id=note.id,
        chunk_index=0,
        content="NullReferenceException requires null checks and guard clauses",
        section="Errors",
        token_count=8,
    )
    db_session.add(chunk)
    await db_session.flush()

    embedding = NoteChunkEmbedding(
        chunk_id=chunk.id,
        embedding_json=json.dumps([0.1] * 128),
        dimensions=128,
        model_name="fallback",
    )
    db_session.add(embedding)
    await db_session.flush()

    service = HybridSearchService(db_session)
    results = await service.search("NullReferenceException guard", limit=5)
    assert len(results) >= 1
    assert results[0]["id"] == note.id
    assert results[0]["score"] >= 0.0

    empty = await service.search("query-with-no-hit-zzz", limit=5)
    assert isinstance(empty, list)


@pytest.mark.asyncio
async def test_hybrid_search_graceful_when_embeddings_table_missing(
    db_session: AsyncSession,
):
    """Search should not crash if semantic table is missing."""
    note = Note(title="LexicalOnly", file_path="inbox/lexical.md", processing_status="completed")
    db_session.add(note)
    await db_session.flush()
    chunk = NoteChunk(
        note_id=note.id,
        chunk_index=0,
        content="SQLite FTS5 tokenizer setup",
        section="DB",
        token_count=4,
    )
    db_session.add(chunk)
    await db_session.flush()

    await db_session.execute(text("DROP TABLE IF EXISTS note_chunk_embeddings"))
    await db_session.flush()

    service = HybridSearchService(db_session)
    results = await service.search("SQLite tokenizer", limit=5)
    assert isinstance(results, list)
    assert len(results) >= 1


@pytest.mark.asyncio
async def test_web_research_note_ingestion(db_session: AsyncSession, tmp_path: Path):
    """Web research ingestion should write in learning folder."""
    original_vault = settings.vault_path
    settings.vault_path = tmp_path / "vault"
    try:
        service = IngestionService(db_session)
        note = await service.create_from_web_research(
            query="FTS5 是什麼",
            answer="FTS5 是 SQLite 的全文檢索模組。",
            sources=[
                {
                    "title": "SQLite FTS5",
                    "url": "https://www.sqlite.org/fts5.html",
                    "snippet": "FTS5 is an SQLite virtual table module.",
                }
            ],
        )
        await db_session.flush()

        assert note.file_path.startswith("learning/")
        saved = settings.vault_path / note.file_path
        assert saved.exists()
        content = saved.read_text(encoding="utf-8")
        assert "## Sources" in content
    finally:
        settings.vault_path = original_vault
