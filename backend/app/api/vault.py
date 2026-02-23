"""Vault API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.vault import (
    VaultFileItem,
    VaultFileListResponse,
    VaultFileReadResponse,
    VaultFileWriteRequest,
    VaultFileWriteResponse,
    VaultReindexItem,
    VaultReindexRequest,
    VaultReindexResponse,
)
from app.services.ingestion import IngestionService
from app.services.vault import VaultService

router = APIRouter(prefix="/vault", tags=["vault"])


@router.get("/files", response_model=VaultFileListResponse)
async def list_vault_files(
    prefix: str = Query(default="", max_length=500),
    limit: int = Query(default=200, ge=1, le=1000),
) -> VaultFileListResponse:
    service = VaultService()
    try:
        items = service.list_files(prefix=prefix, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    payload_items = [
        VaultFileItem(path=item.path, size=item.size, modified_at=item.modified_at)
        for item in items
    ]
    return VaultFileListResponse(prefix=prefix, total=len(payload_items), items=payload_items)


@router.get("/file", response_model=VaultFileReadResponse)
async def read_vault_file(path: str = Query(..., min_length=1, max_length=1000)) -> VaultFileReadResponse:
    service = VaultService()
    try:
        content, info = service.read_file(path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"File not found: {path}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return VaultFileReadResponse(
        path=info.path,
        content=content,
        size=info.size,
        modified_at=info.modified_at,
    )


@router.post("/file", response_model=VaultFileWriteResponse, status_code=status.HTTP_201_CREATED)
async def write_vault_file(payload: VaultFileWriteRequest) -> VaultFileWriteResponse:
    service = VaultService()
    try:
        info = service.write_file(path=payload.path, content=payload.content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return VaultFileWriteResponse(path=info.path, size=info.size, modified_at=info.modified_at)


@router.post("/reindex", response_model=VaultReindexResponse)
async def reindex_vault_files(
    payload: VaultReindexRequest,
    db: AsyncSession = Depends(get_db),
) -> VaultReindexResponse:
    ingestion = IngestionService(db)
    items: list[VaultReindexItem] = []
    processed = 0
    for path in payload.paths:
        try:
            note = await ingestion.create_from_vault_file(path)
            items.append(VaultReindexItem(path=path, note_id=note.id, status="indexed"))
            processed += 1
        except Exception as exc:
            items.append(VaultReindexItem(path=path, status="failed", error=str(exc)))
    return VaultReindexResponse(total=len(payload.paths), processed=processed, items=items)
