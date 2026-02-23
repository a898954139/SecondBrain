"""Schemas for knowledge graph API."""

from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    """Graph node metadata."""

    id: int
    title: str = Field(..., max_length=500)
    file_path: str = Field(..., max_length=1000)
    source_type: str | None = Field(default=None, max_length=50)


class GraphEdge(BaseModel):
    """Relationship between two nodes."""

    source: int
    target: int
    weight: float = Field(..., ge=0.0, le=1.0)
    relation: str = Field(default="semantic", max_length=40)


class GraphResponse(BaseModel):
    """Graph payload for UI rendering."""

    total_nodes: int = Field(..., ge=0)
    total_edges: int = Field(..., ge=0)
    nodes: list[GraphNode]
    edges: list[GraphEdge]
