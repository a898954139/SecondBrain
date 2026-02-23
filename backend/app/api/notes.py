"""Note ingestion API routes."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import Note
from app.schemas.note import (
    NoteBatchCreateFromFile,
    NoteBatchCreateFromUrl,
    NoteBatchItemResult,
    NoteBatchResponse,
    NoteCreateFromFile,
    NoteCreateFromUrl,
    NoteResponse,
)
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


@router.post("/from-url/batch", response_model=NoteBatchResponse)
async def create_notes_from_url_batch(
    payload: NoteBatchCreateFromUrl,
    db: AsyncSession = Depends(get_db),
) -> NoteBatchResponse:
    service = IngestionService(db)
    items: list[NoteBatchItemResult] = []
    succeeded = 0
    failed = 0

    for raw_url in payload.urls:
        url = raw_url.strip()
        if not url:
            items.append(
                NoteBatchItemResult(
                    input_value=raw_url,
                    status="skipped",
                    error="Empty URL entry",
                )
            )
            continue
        try:
            async with db.begin_nested():
                note = await service.create_from_url(url)
            items.append(
                NoteBatchItemResult(
                    input_value=url,
                    status="ingested",
                    note_id=note.id,
                    file_path=note.file_path,
                    title=note.title,
                )
            )
            succeeded += 1
        except Exception as exc:
            failed += 1
            items.append(
                NoteBatchItemResult(
                    input_value=url,
                    status="failed",
                    error=str(exc),
                )
            )

    return NoteBatchResponse(
        total=len(payload.urls),
        processed=len(items),
        succeeded=succeeded,
        failed=failed,
        items=items,
    )


@router.post("/from-file/batch", response_model=NoteBatchResponse)
async def create_notes_from_file_batch(
    payload: NoteBatchCreateFromFile,
    db: AsyncSession = Depends(get_db),
) -> NoteBatchResponse:
    service = IngestionService(db)

    if not payload.file_paths and not payload.folder_paths:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one file path or folder path",
        )

    try:
        expanded = service.collect_files_from_paths(
            file_paths=payload.file_paths,
            folder_paths=payload.folder_paths,
            recursive=payload.recursive,
            include_extensions=payload.include_extensions,
        )
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Path not found: {exc}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to prepare batch inputs: {exc}",
        ) from exc

    items: list[NoteBatchItemResult] = []
    succeeded = 0
    failed = 0

    for file_path in expanded:
        try:
            async with db.begin_nested():
                note = await service.create_from_file(file_path)
            items.append(
                NoteBatchItemResult(
                    input_value=file_path,
                    status="ingested",
                    note_id=note.id,
                    file_path=note.file_path,
                    title=note.title,
                )
            )
            succeeded += 1
        except Exception as exc:
            failed += 1
            items.append(
                NoteBatchItemResult(
                    input_value=file_path,
                    status="failed",
                    error=str(exc),
                )
            )

    return NoteBatchResponse(
        total=len(expanded),
        processed=succeeded + failed,
        succeeded=succeeded,
        failed=failed,
        items=items,
    )


@router.post("/upload/batch", response_model=NoteBatchResponse)
async def create_notes_from_upload_batch(
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
) -> NoteBatchResponse:
    service = IngestionService(db)
    max_bytes = settings.max_file_size_mb * 1024 * 1024

    items: list[NoteBatchItemResult] = []
    succeeded = 0
    failed = 0

    for upload in files:
        name = upload.filename or "uploaded"
        try:
            raw = await upload.read()
            if len(raw) > max_bytes:
                raise ValueError(
                    f"File too large ({len(raw)} bytes), limit={settings.max_file_size_mb}MB"
                )
            text = raw.decode("utf-8", errors="ignore")
            if not text.strip():
                raise ValueError("File is empty or non-text")

            async with db.begin_nested():
                note = await service.create_from_uploaded_text(name, text)

            items.append(
                NoteBatchItemResult(
                    input_value=name,
                    status="ingested",
                    note_id=note.id,
                    file_path=note.file_path,
                    title=note.title,
                )
            )
            succeeded += 1
        except Exception as exc:
            failed += 1
            items.append(
                NoteBatchItemResult(
                    input_value=name,
                    status="failed",
                    error=str(exc),
                )
            )

    return NoteBatchResponse(
        total=len(files),
        processed=succeeded + failed,
        succeeded=succeeded,
        failed=failed,
        items=items,
    )
