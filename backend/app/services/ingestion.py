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

from app.config import settings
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


def _escape_yaml_value(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _render_note_markdown(
    title: str,
    content: str,
    *,
    note_id: int,
    file_path: str,
    source_type: str,
    source_url: str | None,
    source_file: str | None,
    indexed_at: datetime | None,
) -> str:
    lines = [
        "---",
        f"id: {note_id}",
        f"title: {_escape_yaml_value(title)}",
        f'file_path: {_escape_yaml_value(file_path)}',
        f'source_type: {_escape_yaml_value(source_type)}',
    ]
    if source_url:
        lines.append(f"source_url: {_escape_yaml_value(source_url)}")
    if source_file:
        lines.append(f"source_file: {_escape_yaml_value(source_file)}")
    if indexed_at:
        lines.append(f"indexed_at: {_escape_yaml_value(indexed_at.isoformat())}")
    lines.extend(["---", "", f"# {title}", "", content.strip(), ""])
    return "\n".join(lines)


class IngestionService:
    """Handle note ingestion and incremental indexing."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding = EmbeddingService()

    async def create_from_file(self, file_path: str) -> Note:
        source_file = Path(file_path)
        content = source_file.read_text(encoding="utf-8", errors="ignore")
        title = source_file.stem or source_file.name
        file_name = source_file.stem if source_file.suffix else source_file.name
        vault_path = f"inbox/{file_name}.md"
        return await self._upsert_and_index(
            title=title,
            content=content,
            file_path=vault_path,
            source_type="file",
            source_file=str(source_file),
        )

    async def create_from_uploaded_text(self, filename: str, content: str) -> Note:
        """Ingest text content received from browser upload."""
        clean_name = filename.strip() or "uploaded"
        stem = Path(clean_name).stem or clean_name
        safe_name = _safe_note_filename(stem)
        vault_path = f"inbox/upload_{safe_name}.md"
        return await self._upsert_and_index(
            title=stem[:500],
            content=content,
            file_path=vault_path,
            source_type="file",
            source_file=f"upload:{clean_name}",
        )

    async def create_from_vault_file(self, relative_path: str) -> Note:
        vault_root = settings.get_vault_path().resolve()
        relative = relative_path.strip().lstrip("/")
        if not relative:
            raise ValueError("Vault relative path must not be empty")
        source_file = (vault_root / relative).resolve()
        if not str(source_file).startswith(str(vault_root)):
            raise ValueError("Vault path escapes configured root")
        if not source_file.exists() or not source_file.is_file():
            raise FileNotFoundError(relative_path)
        content = source_file.read_text(encoding="utf-8", errors="ignore")
        title = source_file.stem or source_file.name
        return await self._upsert_and_index(
            title=title,
            content=content,
            file_path=source_file.relative_to(vault_root).as_posix(),
            source_type="vault",
            source_file=str(source_file),
        )

    def collect_files_from_paths(
        self,
        *,
        file_paths: list[str],
        folder_paths: list[str],
        recursive: bool,
        include_extensions: list[str] | None,
    ) -> list[str]:
        """Expand explicit file paths and folder scans into a deduplicated file list."""
        normalized_exts: set[str] = set()
        for ext in include_extensions or []:
            cleaned = ext.strip().lower()
            if not cleaned:
                continue
            if not cleaned.startswith("."):
                cleaned = f".{cleaned}"
            normalized_exts.add(cleaned)

        gathered: list[str] = []
        seen: set[str] = set()

        def _accept(path: Path) -> bool:
            if not path.is_file():
                return False
            if not normalized_exts:
                return True
            return path.suffix.lower() in normalized_exts

        def _add(path: Path) -> None:
            resolved = str(path.resolve())
            if resolved in seen:
                return
            seen.add(resolved)
            gathered.append(resolved)

        for file_path in file_paths:
            candidate = Path(file_path.strip())
            if not candidate.exists() or not candidate.is_file():
                raise FileNotFoundError(file_path)
            if _accept(candidate):
                _add(candidate)

        for folder_path in folder_paths:
            folder = Path(folder_path.strip())
            if not folder.exists() or not folder.is_dir():
                raise FileNotFoundError(folder_path)
            iterator = folder.rglob("*") if recursive else folder.glob("*")
            for candidate in iterator:
                if _accept(candidate):
                    _add(candidate)

        return gathered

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

    async def create_from_web_research(
        self,
        query: str,
        answer: str,
        sources: list[dict[str, str]],
    ) -> Note:
        title = f"web research {query}".strip()[:500]
        safe_name = _safe_note_filename(title)
        vault_path = f"learning/{safe_name}.md"
        source_url = next((s.get("url") for s in sources if s.get("url")), None)
        lines = [
            "## Query",
            "",
            query.strip(),
            "",
            "## Answer",
            "",
            answer.strip(),
            "",
            "## Sources",
            "",
        ]
        for idx, source in enumerate(sources, start=1):
            src_title = source.get("title") or "Untitled source"
            src_url = source.get("url") or ""
            src_snippet = source.get("snippet") or ""
            lines.append(f"{idx}. [{src_title}]({src_url})")
            if src_snippet:
                lines.append(f"   - {src_snippet}")
            src_markdown = source.get("markdown") or ""
            if src_markdown:
                lines.append("")
                lines.append(f"### Source {idx} Extract")
                lines.append("")
                lines.append(src_markdown[:8000])
                lines.append("")
        content = "\n".join(lines)
        return await self._upsert_and_index(
            title=title,
            content=content,
            file_path=vault_path,
            source_type="web_research",
            source_url=source_url,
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
        self._write_to_vault(
            note_id=note.id,
            title=title,
            content=content,
            file_path=file_path,
            source_type=source_type,
            source_url=source_url,
            source_file=source_file,
            indexed_at=note.indexed_at,
        )
        await self.db.flush()
        return note

    def _write_to_vault(
        self,
        *,
        note_id: int,
        title: str,
        content: str,
        file_path: str,
        source_type: str,
        source_url: str | None,
        source_file: str | None,
        indexed_at: datetime | None,
    ) -> None:
        vault_root = settings.get_vault_path()
        output_path = vault_root / file_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        markdown = _render_note_markdown(
            title=title,
            content=content,
            note_id=note_id,
            file_path=file_path,
            source_type=source_type,
            source_url=source_url,
            source_file=source_file,
            indexed_at=indexed_at,
        )
        output_path.write_text(markdown, encoding="utf-8")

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
