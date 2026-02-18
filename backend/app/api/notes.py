"""Note ingestion API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Note
from app.schemas.note import NoteCreateFromFile, NoteCreateFromUrl, NoteResponse
from app.services.ingestion import IngestionService

router = APIRouter(prefix="/notes", tags=["notes"])


def _to_note_response(note: Note) -> NoteResponse:
    return NoteResponse(
        id=note.id,
        title=note.title,
        file_path=note.file_path,
        source_type=note.source_type,
        source_url=note.source_url,
        source_file=note.source_file,
        summary=note.summary,
        structured_summary=None,
        tags=[],
        related_notes=[],
        word_count=note.word_count,
        processing_status=note.processing_status,
        created_at=note.created_at,
        updated_at=note.updated_at,
    )


@router.post("/from-file", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
async def create_note_from_file(
    payload: NoteCreateFromFile,
    db: AsyncSession = Depends(get_db),
) -> NoteResponse:
    service = IngestionService(db)
    try:
        note = await service.create_from_file(payload.file_path)
        await db.refresh(note)
        return _to_note_response(note)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File not found: {payload.file_path}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to ingest file: {exc}",
        ) from exc


@router.post("/from-url", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
async def create_note_from_url(
    payload: NoteCreateFromUrl,
    db: AsyncSession = Depends(get_db),
) -> NoteResponse:
    service = IngestionService(db)
    try:
        note = await service.create_from_url(payload.url)
        await db.refresh(note)
        return _to_note_response(note)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to ingest URL: {exc}",
        ) from exc
