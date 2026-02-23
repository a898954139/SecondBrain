"""Hybrid retrieval service (FTS5 + embeddings)."""

import json
import re
from math import isfinite
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import noload, selectinload

from app.models import Note
from app.services.embedding import EmbeddingService, cosine_similarity


class HybridSearchService:
    """Run lexical and semantic retrieval, then fuse scores."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding = EmbeddingService()

    async def search(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        lexical = await self._lexical_search(query, limit=limit * 3)
        semantic = await self._semantic_search(query, limit=limit * 3)

        merged: dict[int, dict[str, Any]] = {}
        for row in lexical:
            entry = merged.setdefault(row["chunk_id"], {"lexical": 0.0, "semantic": 0.0})
            entry.update(row)
            entry["lexical"] = max(entry["lexical"], row["lexical_score"])
        for row in semantic:
            entry = merged.setdefault(row["chunk_id"], {"lexical": 0.0, "semantic": 0.0})
            entry.update(row)
            entry["semantic"] = max(entry["semantic"], row["semantic_score"])

        if not merged:
            return []

        ranked = []
        for chunk_id, row in merged.items():
            score = 0.45 * row.get("lexical", 0.0) + 0.55 * row.get("semantic", 0.0)
            if not isfinite(score):
                score = 0.0
            row["score"] = score
            row["chunk_id"] = chunk_id
            ranked.append(row)
        ranked.sort(key=lambda x: x["score"], reverse=True)
        top = ranked[: limit * 2]

        note_ids = list({int(x["note_id"]) for x in top})
        notes = await self._load_notes(note_ids)

        results = []
        for row in top:
            note = notes.get(int(row["note_id"]))
            if note is None:
                continue
            results.append(
                {
                    "id": note.id,
                    "title": note.title,
                    "file_path": note.file_path,
                    "summary": note.summary,
                    "tags": [tag.name for tag in note.tags],
                    "score": row["score"],
                    "snippet": row.get("snippet") or row.get("content", "")[:280],
                }
            )

        # Deduplicate by note id while preserving best score.
        seen: set[int] = set()
        deduped = []
        for item in sorted(results, key=lambda x: x["score"], reverse=True):
            if item["id"] in seen:
                continue
            seen.add(item["id"])
            deduped.append(item)
            if len(deduped) >= limit:
                break
        return deduped

    async def _lexical_search(self, query: str, limit: int) -> list[dict[str, Any]]:
        safe_query = self._prepare_fts_query(query)
        if not safe_query:
            return []
        stmt = text(
            """
            SELECT
              nc.id AS chunk_id,
              nc.note_id AS note_id,
              nc.content AS content,
              snippet(note_chunks_fts, 0, '[', ']', ' ... ', 32) AS snippet,
              bm25(note_chunks_fts) AS bm
            FROM note_chunks_fts
            JOIN note_chunks nc ON nc.id = note_chunks_fts.rowid
            WHERE note_chunks_fts MATCH :query
            ORDER BY bm25(note_chunks_fts)
            LIMIT :limit
            """
        )
        try:
            rows = (
                await self.db.execute(stmt, {"query": safe_query, "limit": limit})
            ).mappings().all()
        except OperationalError:
            return []
        results: list[dict[str, Any]] = []
        for row in rows:
            bm = float(row["bm"]) if row["bm"] is not None else 0.0
            lexical_score = 1.0 / (1.0 + abs(bm))
            results.append(
                {
                    "chunk_id": int(row["chunk_id"]),
                    "note_id": int(row["note_id"]),
                    "content": str(row["content"]),
                    "snippet": str(row["snippet"]) if row["snippet"] is not None else None,
                    "lexical_score": lexical_score,
                }
            )
        return results

    def _prepare_fts_query(self, query: str) -> str:
        raw = query.strip()
        if not raw:
            return ""
        tokens = re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", raw)
        if not tokens:
            return ""
        stop_words = {
            "a",
            "an",
            "the",
            "is",
            "are",
            "what",
            "which",
            "how",
            "why",
            "when",
            "where",
            "to",
            "of",
            "for",
            "in",
            "on",
            "and",
            "or",
        }
        filtered_tokens = []
        for token in tokens:
            lowered = token.lower()
            if lowered in stop_words and token.isascii():
                continue
            filtered_tokens.append(token)
        if filtered_tokens:
            tokens = filtered_tokens
        escaped_tokens = [t.replace('"', '""') for t in tokens if t]
        # FTS5 query as OR terms gives better recall than forced phrase mode.
        return " OR ".join(f'"{token}"' for token in escaped_tokens)

    async def _semantic_search(
        self, query: str, limit: int
    ) -> list[dict[str, Any]]:
        query_vec = await self.embedding.embed_text(query)
        stmt = (
            text(
                """
                SELECT
                  nc.id AS chunk_id,
                  nc.note_id AS note_id,
                  nc.content AS content,
                  nce.embedding_json AS embedding_json
                FROM note_chunk_embeddings nce
                JOIN note_chunks nc ON nc.id = nce.chunk_id
                """
            )
        )
        try:
            rows = (await self.db.execute(stmt)).mappings().all()
        except OperationalError:
            return []
        scored: list[dict[str, Any]] = []
        for row in rows:
            try:
                emb = json.loads(str(row["embedding_json"]))
            except Exception:
                continue
            score = cosine_similarity(query_vec, [float(x) for x in emb])
            scored.append(
                {
                    "chunk_id": int(row["chunk_id"]),
                    "note_id": int(row["note_id"]),
                    "content": str(row["content"]),
                    "semantic_score": (score + 1.0) / 2.0,
                }
            )
        scored.sort(key=lambda x: x["semantic_score"], reverse=True)
        return scored[:limit]

    async def _load_notes(self, note_ids: list[int]) -> dict[int, Note]:
        if not note_ids:
            return {}
        query = (
            select(Note)
            .options(
                selectinload(Note.tags),
                noload(Note.chunks),
                noload(Note.outgoing_links),
                noload(Note.incoming_links),
            )
            .where(Note.id.in_(note_ids))
        )
        notes = (await self.db.execute(query)).scalars().all()
        return {note.id: note for note in notes}
