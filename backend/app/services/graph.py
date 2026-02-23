"""Knowledge graph construction service."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Note, NoteLink
from app.services.search import HybridSearchService


class GraphService:
    """Build a note relationship graph for prototype UI."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.search = HybridSearchService(db)

    async def build_graph(
        self,
        *,
        limit: int = 40,
        neighbors: int = 3,
        min_score: float = 0.35,
        semantic_seed_limit: int = 120,
    ) -> dict[str, Any]:
        notes = await self._load_notes(limit=limit)
        if not notes:
            return {"nodes": [], "edges": [], "total_nodes": 0, "total_edges": 0}

        note_ids = {note.id for note in notes}
        edges_map: dict[tuple[int, int], dict[str, Any]] = {}

        links = await self._load_explicit_links(note_ids)
        for link in links:
            self._upsert_edge(
                edges_map,
                source=link.source_note_id,
                target=link.target_note_id,
                weight=float(link.similarity_score or 0.7),
                relation=f"link:{link.link_type}",
            )

        semantic_seed_limit = max(1, semantic_seed_limit)
        semantic_notes = notes[: min(len(notes), semantic_seed_limit)]

        for note in semantic_notes:
            ranked = await self.search.search(query=note.title, limit=max(neighbors + 2, 3))
            added = 0
            for item in ranked:
                target_id = int(item["id"])
                if target_id == note.id or target_id not in note_ids:
                    continue
                weight = max(0.0, min(1.0, float(item.get("score") or 0.0)))
                if weight < min_score:
                    continue
                self._upsert_edge(
                    edges_map,
                    source=note.id,
                    target=target_id,
                    weight=weight,
                    relation="semantic",
                )
                added += 1
                if added >= neighbors:
                    break

        nodes = [
            {
                "id": note.id,
                "title": note.title,
                "file_path": note.file_path,
                "source_type": note.source_type,
            }
            for note in notes
        ]
        edges = sorted(edges_map.values(), key=lambda x: x["weight"], reverse=True)
        return {
            "nodes": nodes,
            "edges": edges,
            "total_nodes": len(nodes),
            "total_edges": len(edges),
        }

    async def _load_notes(self, *, limit: int) -> list[Note]:
        stmt = select(Note).order_by(Note.updated_at.desc(), Note.id.desc()).limit(limit)
        return list((await self.db.execute(stmt)).scalars().all())

    async def _load_explicit_links(self, note_ids: set[int]) -> list[NoteLink]:
        if not note_ids:
            return []
        stmt = select(NoteLink).where(
            NoteLink.source_note_id.in_(note_ids),
            NoteLink.target_note_id.in_(note_ids),
        )
        return list((await self.db.execute(stmt)).scalars().all())

    def _upsert_edge(
        self,
        edges_map: dict[tuple[int, int], dict[str, Any]],
        *,
        source: int,
        target: int,
        weight: float,
        relation: str,
    ) -> None:
        a, b = sorted((int(source), int(target)))
        if a == b:
            return
        key = (a, b)
        current = edges_map.get(key)
        if current is None or weight > float(current["weight"]):
            edges_map[key] = {
                "source": a,
                "target": b,
                "weight": weight,
                "relation": relation,
            }
