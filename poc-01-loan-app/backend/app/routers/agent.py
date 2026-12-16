from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.agent_service import run_agent_query, stream_agent_query
from app.utils.auth import get_current_user

router = APIRouter(prefix="/agent", tags=["Phase 3 Agent"])


class AgentQueryRequest(BaseModel):
    question: str


class AgentQueryResponse(BaseModel):
    answer: str
    sources: list[str] = []
    tool_calls: list[dict] = []
    metadata: dict = {}


@router.post("/query", response_model=AgentQueryResponse)
async def query_agent(
    request: AgentQueryRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    _ = current_user
    result = await run_agent_query(request.question, db)
    return AgentQueryResponse(**result)


@router.post("/stream")
async def stream_agent(
    request: AgentQueryRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    _ = current_user
    return StreamingResponse(
        stream_agent_query(request.question, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
