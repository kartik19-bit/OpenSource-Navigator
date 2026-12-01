from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.rag.pipeline import answer_question, stream_answer_question

router = APIRouter(prefix="/api/v1", tags=["RAG"])


class ChatHistoryItem(BaseModel):
    role: str
    content: str


class QueryRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    chat_history: list[ChatHistoryItem] = Field(default_factory=list)


class SourceResponse(BaseModel):
    label: str | None = None
    title: str | None = None
    source_type: str | None = None
    url: str | None = None
    document_id: str | None = None
    chunk_id: str | None = None


class ContextStats(BaseModel):
    retrieved_chunks: int = 0
    used_chunks: int = 0
    estimated_context_tokens: int = 0


class GuardrailStatus(BaseModel):
    passed: bool = True
    stage: str | None = None
    reason: str | None = None
    evidence_confidence: float | None = None
    citation_valid: bool | None = None


class QueryResponse(BaseModel):
    query: str
    answer: str
    sources: list[SourceResponse]
    citation_validation: dict | None = None
    context_stats: ContextStats | None = None
    guardrail_status: GuardrailStatus | None = None


@router.post("/query", response_model=QueryResponse)
def query_rag(
    request: QueryRequest,
    db: Session = Depends(get_db),
):
    try:
        result = answer_question(
            db=db,
            query=request.query,
            chat_history=[item.model_dump() for item in request.chat_history],
        )

        context_stats = {
            "retrieved_chunks": result.get("retrieved_chunks", 0),
            "used_chunks": result.get("used_chunks", 0),
            "estimated_context_tokens": result.get("estimated_context_tokens", 0),
        }

        return {
            "query": result["query"],
            "answer": result["answer"],
            "sources": result.get("sources", []),
            "citation_validation": result.get("citation_validation"),
            "context_stats": context_stats,
            "guardrail_status": result.get("guardrail_status"),
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing your question.",
        )


@router.post("/query/stream")
def query_rag_stream(
    request: QueryRequest,
    db: Session = Depends(get_db),
):
    """
    Streams RAG response using Server-Sent Events (SSE).
    Sends immediate metadata ('event: meta'), live token deltas ('event: delta'),
    and final validation ('event: done'). Supports conversational chat memory.
    """
    try:
        generator = stream_answer_question(
            db=db,
            query=request.query,
            chat_history=[item.model_dump() for item in request.chat_history],
        )
        return StreamingResponse(
            generator,
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
