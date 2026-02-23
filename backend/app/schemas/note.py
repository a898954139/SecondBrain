"""Note-related Pydantic schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NoteBase(BaseModel):
    """Base note schema."""

    title: str = Field(..., max_length=500, description="Note title")
    source_type: str | None = Field(None, max_length=50, description="Source type")
    source_url: str | None = Field(None, description="Original URL if applicable")
    source_file: str | None = Field(None, description="Original file path if applicable")
    summary: str | None = Field(None, description="AI-generated summary")


class NoteCreate(NoteBase):
    """Schema for creating a note."""

    file_path: str = Field(..., max_length=1000, description="Path in vault")
    content: str | None = Field(None, description="Note content")
    tags: list[str] = Field(default_factory=list, description="List of tag names")


class NoteCreateFromUrl(BaseModel):
    """Schema for creating a note from URL."""

    url: str = Field(..., description="URL to extract content from")
    auto_categorize: bool = Field(True, description="Auto-categorize using AI")
    auto_link: bool = Field(True, description="Auto-link to related notes")
    model: str | None = Field(None, description="AI model to use")


class NoteCreateFromFile(BaseModel):
    """Schema for creating a note from file."""

    file_path: str = Field(..., description="Path to the file")
    auto_categorize: bool = Field(True, description="Auto-categorize using AI")
    auto_link: bool = Field(True, description="Auto-link to related notes")
    model: str | None = Field(None, description="AI model to use")


class NoteBatchCreateFromUrl(BaseModel):
    """Schema for batch creating notes from URLs."""

    urls: list[str] = Field(..., min_length=1, max_length=200, description="URLs to ingest")


class NoteBatchCreateFromFile(BaseModel):
    """Schema for batch creating notes from files/folders."""

    file_paths: list[str] = Field(
        default_factory=list, max_length=500, description="Absolute file paths"
    )
    folder_paths: list[str] = Field(
        default_factory=list, max_length=100, description="Absolute folder paths"
    )
    recursive: bool = Field(
        True, description="Whether to scan folders recursively for files"
    )
    include_extensions: list[str] = Field(
        default_factory=lambda: [".md", ".markdown", ".txt"],
        max_length=30,
        description="Allowed file extensions (empty means allow all)",
    )


class NoteBatchItemResult(BaseModel):
    """Per-item status for batch ingestion."""

    input_value: str
    status: str = Field(..., description="ingested | failed | skipped")
    note_id: int | None = None
    file_path: str | None = None
    title: str | None = None
    error: str | None = None


class NoteBatchResponse(BaseModel):
    """Batch ingestion response."""

    total: int
    processed: int
    succeeded: int
    failed: int
    items: list[NoteBatchItemResult] = Field(default_factory=list)


class NoteUpdate(BaseModel):
    """Schema for updating a note."""

    title: str | None = Field(None, max_length=500)
    summary: str | None = None
    tags: list[str] | None = None
    content: str | None = None


class NoteLinkResponse(BaseModel):
    """Schema for note link in response."""

    id: int
    title: str
    similarity: float | None = None
    link_type: str = "related"


class TagResponse(BaseModel):
    """Schema for tag in response."""

    id: int
    name: str
    category: str | None = None

    model_config = ConfigDict(from_attributes=True)


class NoteSummary(BaseModel):
    """Structured summary from AI."""

    main_points: list[str] = Field(default_factory=list, description="Main points")
    keywords: list[str] = Field(default_factory=list, description="Keywords")
    conclusion: str | None = Field(None, description="Conclusion")


class NoteResponse(BaseModel):
    """Schema for note in response."""

    id: int
    title: str
    file_path: str
    source_type: str | None = None
    source_url: str | None = None
    source_file: str | None = None
    summary: str | None = None
    structured_summary: NoteSummary | None = None
    tags: list[str] = Field(default_factory=list)
    related_notes: list[NoteLinkResponse] = Field(default_factory=list)
    word_count: int | None = None
    processing_status: str = "completed"
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NoteListResponse(BaseModel):
    """Schema for paginated note list."""

    items: list[NoteResponse]
    total: int
    page: int
    page_size: int
    pages: int


class NoteSearchResult(BaseModel):
    """Schema for search result."""

    id: int
    title: str
    file_path: str
    summary: str | None = None
    tags: list[str] = Field(default_factory=list)
    score: float | None = None
    snippet: str | None = None

    model_config = ConfigDict(from_attributes=True)


class NoteSearchResponse(BaseModel):
    """Schema for search response."""

    items: list[NoteSearchResult]
    total: int
    query: str
