"""Ingestion pipeline: normalize, chunk, embed, and index."""

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit, urlunsplit

import httpx
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Note, NoteChunk, NoteChunkEmbedding
from app.services.chunker import split_markdown_semantic
from app.services.embedding import EmbeddingService


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _strip_html_to_text(content: str) -> str:
    # Basic fallback sanitizer. Full readability extraction can be added later.
    return re.sub(r"<[^>]+>", " ", content).replace("&nbsp;", " ").strip()


def _normalize_source_url(url: str) -> str:
    """Normalize URL for storage/index identity.

    Current policy:
    - keep scheme/netloc/path
    - drop query and fragment to avoid noisy note identity/path
    """
    parsed = urlsplit(url.strip())
    path = parsed.path or "/"
    return urlunsplit((parsed.scheme, parsed.netloc, path, "", ""))


def _derive_title_from_url(url: str) -> str:
    """Create a readable title from URL path/domain."""
    parsed = urlsplit(url)
    raw_segment = (parsed.path.rsplit("/", 1)[-1] or "").strip("/")
    base = unquote(raw_segment) if raw_segment else parsed.netloc or "web-note"
    cleaned = re.sub(r"\.[A-Za-z0-9]{1,8}$", "", base)
    cleaned = cleaned.replace("-", " ").replace("_", " ").strip()
    return (cleaned or "web-note")[:500]


def _safe_note_filename(name: str) -> str:
    """Sanitize a title for vault filename safety and readability."""
    normalized = re.sub(r"\s+", " ", name).strip()
    # Keep letters/numbers/CJK/space/dot/hyphen/underscore.
    safe = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff ._-]", "", normalized)
    safe = re.sub(r"\s+", "_", safe).strip("._")
    return (safe or "web-note")[:180]


class IngestionService:
    """Handle note ingestion and incremental indexing."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding = EmbeddingService()

    async def create_from_file(self, file_path: str) -> Note:
        source_file = Path(file_path)
        content = source_file.read_text(encoding="utf-8", errors="ignore")
        title = source_file.stem or source_file.name
        vault_path = f"inbox/{source_file.name}.md"
        return await self._upsert_and_index(
            title=title,
            content=content,
            file_path=vault_path,
            source_type="file",
            source_file=str(source_file),
        )

    async def create_from_url(self, url: str) -> Note:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            response = await client.get(url, headers={"Accept": "text/markdown,text/html"})
            response.raise_for_status()
            raw = response.text
        normalized_url = _normalize_source_url(str(response.url))
        content_type = response.headers.get("content-type", "")
        content = raw if "markdown" in content_type else _strip_html_to_text(raw)
        title = _derive_title_from_url(normalized_url)
        safe_name = _safe_note_filename(title)
        vault_path = f"inbox/{safe_name}.md"
        return await self._upsert_and_index(
            title=title[:500],
            content=content,
            file_path=vault_path,
            source_type="url",
            source_url=normalized_url,
        )

    async def _upsert_and_index(
        self,
        title: str,
        content: str,
        file_path: str,
        source_type: str,
        source_url: str | None = None,
        source_file: str | None = None,
    ) -> Note:
        content_hash = _sha256(content)
        stmt = select(Note).where(Note.file_path == file_path)
        existing = (await self.db.execute(stmt)).scalar_one_or_none()

        if existing and existing.content_hash == content_hash:
            return existing

        if existing:
            note = existing
            note.title = title
            note.source_type = source_type
            note.source_url = source_url
            note.source_file = source_file
            note.word_count = len(content.split())
            note.content_hash = content_hash
            note.processing_status = "processing"
            await self.db.flush()
        else:
            note = Note(
                title=title,
                file_path=file_path,
                source_type=source_type,
                source_url=source_url,
                source_file=source_file,
                word_count=len(content.split()),
                content_hash=content_hash,
                processing_status="processing",
            )
            self.db.add(note)
            await self.db.flush()

        await self._reindex_chunks(note, content)
        note.processing_status = "completed"
        note.indexed_at = datetime.now(UTC)
        note.embedding_model = self.embedding.model_name
        await self.db.flush()
        return note

    async def _reindex_chunks(self, note: Note, content: str) -> None:
        await self.db.execute(
            delete(NoteChunkEmbedding).where(
                NoteChunkEmbedding.chunk_id.in_(
                    select(NoteChunk.id).where(NoteChunk.note_id == note.id)
                )
            )
        )
        await self.db.execute(delete(NoteChunk).where(NoteChunk.note_id == note.id))

        chunks = split_markdown_semantic(content)
        for chunk in chunks:
            chunk_row = NoteChunk(
                note_id=note.id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                section=chunk.section,
                token_count=chunk.token_count,
            )
            self.db.add(chunk_row)
            await self.db.flush()

            embedding = await self.embedding.embed_text(chunk.content)
            embedding_row = NoteChunkEmbedding(
                chunk_id=chunk_row.id,
                embedding_json=json.dumps(embedding),
                dimensions=len(embedding),
                model_name=self.embedding.model_name,
            )
            self.db.add(embedding_row)
