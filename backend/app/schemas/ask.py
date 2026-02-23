"""Schemas for ask-with-learning workflow."""

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """Ask payload."""

    query: str = Field(..., min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=20)
    auto_learn: bool = Field(default=True)


class AskSource(BaseModel):
    """Single source used in final answer."""

    source_type: str
    title: str
    url: str | None = None
    snippet: str | None = None
    score: float | None = None


class AskResponse(BaseModel):
    """Ask response with traceable sources and learning output."""

    query: str
    answer: str
    used_web: bool
    confidence: float = Field(ge=0.0, le=1.0)
    sources: list[AskSource] = Field(default_factory=list)
    learned_note_id: int | None = None
    learned_file_path: str | None = None
    intent: str | None = None
    rewritten_query: str | None = None
    subqueries: list[str] = Field(default_factory=list)
    retry_count: int = 0
    route_used_llm: bool = False
    judge_used_llm_count: int = 0
    synthesis_used_llm: bool = False
    decision_reason: str | None = None
