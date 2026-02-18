"""Hybrid search API routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.note import NoteSearchResponse, NoteSearchResult
from app.services.search import HybridSearchService

router = APIRouter(tags=["search"])


@router.get("/search", response_model=NoteSearchResponse)
async def search_notes(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(10, ge=1, le=50, description="Max results"),
    db: AsyncSession = Depends(get_db),
) -> NoteSearchResponse:
    service = HybridSearchService(db)
    items = await service.search(query=q, limit=limit)
    return NoteSearchResponse(
        query=q,
        total=len(items),
        items=[NoteSearchResult(**item) for item in items],
    )
