from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import logging

from app.services.rag_service import answer_question, health_status, stream_answer

router = APIRouter(prefix="/rag", tags=["RAG Chatbot"])

# Logger
logger = logging.getLogger(__name__)

EMPTY_QUESTION_ERROR = "Question cannot be empty"


class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    sources: list = []


@router.post("/query", response_model=QueryResponse)
async def query_rag(request: QueryRequest):
    """
    Query the RAG chatbot about loan-related topics
    """
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail=EMPTY_QUESTION_ERROR)

    try:
        logger.info(f"RAG Query received: {request.question}")
        response_data = await answer_question(request.question)

        return QueryResponse(
            answer=response_data["answer"],
            sources=response_data.get("sources", [])
        )
    except Exception as e:
        logger.error(f"Error in RAG query: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail="Error processing your question. Please try again later."
        )


@router.post("/stream")
async def query_rag_stream(request: QueryRequest):
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail=EMPTY_QUESTION_ERROR)

    return StreamingResponse(
        stream_answer(request.question),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/stream")
async def query_rag_stream_get(question: str):
    if not question or not question.strip():
        raise HTTPException(status_code=400, detail=EMPTY_QUESTION_ERROR)

    return StreamingResponse(
        stream_answer(question),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/health")
async def rag_health():
    """
    Check if RAG service is available
    """
    return await health_status()
