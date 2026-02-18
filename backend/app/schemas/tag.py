"""Tag Pydantic schemas."""

from pydantic import BaseModel, ConfigDict, Field


class TagBase(BaseModel):
    """Base tag schema."""

    name: str = Field(..., max_length=100, description="Tag name")
    category: str | None = Field(None, max_length=100, description="Tag category")


class TagCreate(TagBase):
    """Schema for creating a tag."""

    pass


class TagResponse(TagBase):
    """Schema for tag in response."""

    id: int
    note_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class TagListResponse(BaseModel):
    """Schema for tag list."""

    items: list[TagResponse]
    total: int
