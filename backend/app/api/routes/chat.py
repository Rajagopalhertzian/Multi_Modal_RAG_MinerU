"""
Chat API routes - streaming chat with citations.
"""
import json
from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ChatRequest, ChatMessage, ChatCitation, ErrorResponse
from app.db.session import get_db
from app.rag.answer import generate_streaming_answer
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.post(
    "/chat",
    summary="Streaming chat",
    description="Chat with streaming response and citations",
    response_class=StreamingResponse,
)
async def chat_stream(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """Stream chat response with citations."""

    async def event_generator():
        """Generate SSE events for streaming chat."""
        try:
            # Send initial event
            yield f"event: start\ndata: {json.dumps({'status': 'started'})}\n\n"

            async for event in generate_streaming_answer(
                db=db,
                message=request.message,
                conversation_history=[msg.model_dump() for msg in request.conversation_history],
                document_ids=request.document_ids,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                top_k=request.top_k,
                use_mmr=request.use_mmr,
            ):
                yield f"event: {event['type']}\ndata: {json.dumps(event['data'])}\n\n"

            # Send done event
            yield f"event: done\ndata: {json.dumps({'status': 'completed'})}\n\n"

        except Exception as e:
            logger.exception("chat_stream_failed", error=str(e))
            yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


@router.post(
    "/chat/simple",
    summary="Simple chat (non-streaming)",
    description="Chat with non-streaming response for simpler clients",
)
async def chat_simple(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """Non-streaming chat response."""
    from app.rag.answer import generate_answer

    try:
        result = await generate_answer(
            db=db,
            message=request.message,
            conversation_history=[msg.model_dump() for msg in request.conversation_history],
            document_ids=request.document_ids,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            top_k=request.top_k,
            use_mmr=request.use_mmr,
        )

        return result

    except Exception as e:
        logger.exception("chat_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Chat failed",
        )