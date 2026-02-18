"""Ask API routes with autonomous learning fallback."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.ask import AskRequest, AskResponse
from app.services.answering import AnswerService

router = APIRouter(tags=["ask"])


@router.post("/ask", response_model=AskResponse)
async def ask_question(
    payload: AskRequest,
    db: AsyncSession = Depends(get_db),
) -> AskResponse:
    service = AnswerService(db)
    response = await service.ask(
        query=payload.query,
        limit=payload.limit,
        auto_learn=payload.auto_learn,
    )
    return AskResponse(**response)
