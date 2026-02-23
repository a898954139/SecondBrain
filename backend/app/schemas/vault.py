"""Schemas for vault API."""

from pydantic import BaseModel, Field


class VaultFileItem(BaseModel):
    path: str
    size: int
    modified_at: str


class VaultFileListResponse(BaseModel):
    prefix: str
    total: int
    items: list[VaultFileItem] = Field(default_factory=list)


class VaultFileReadResponse(BaseModel):
    path: str
    content: str
    size: int
    modified_at: str


class VaultFileWriteRequest(BaseModel):
    path: str = Field(..., min_length=1, max_length=1000)
    content: str = Field(default="")


class VaultFileWriteResponse(BaseModel):
    path: str
    size: int
    modified_at: str


class VaultReindexRequest(BaseModel):
    paths: list[str] = Field(default_factory=list, min_length=1, max_length=100)


class VaultReindexItem(BaseModel):
    path: str
    note_id: int | None = None
    status: str
    error: str | None = None


class VaultReindexResponse(BaseModel):
    total: int
    processed: int
    items: list[VaultReindexItem] = Field(default_factory=list)
