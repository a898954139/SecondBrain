"""Knowledge graph API routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.graph import GraphEdge, GraphNode, GraphResponse
from app.services.graph import GraphService

router = APIRouter(tags=["graph"])


@router.get("/graph", response_model=GraphResponse)
async def get_graph(
    limit: int = Query(default=40, ge=1, le=1500),
    neighbors: int = Query(default=3, ge=1, le=20),
    min_score: float = Query(default=0.35, ge=0.0, le=1.0),
    semantic_seed_limit: int = Query(default=120, ge=1, le=300),
    db: AsyncSession = Depends(get_db),
) -> GraphResponse:
    service = GraphService(db)
    payload = await service.build_graph(
        limit=limit,
        neighbors=neighbors,
        min_score=min_score,
        semantic_seed_limit=semantic_seed_limit,
    )
    return GraphResponse(
        total_nodes=payload["total_nodes"],
        total_edges=payload["total_edges"],
        nodes=[GraphNode(**node) for node in payload["nodes"]],
        edges=[GraphEdge(**edge) for edge in payload["edges"]],
    )
