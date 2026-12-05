"""
Search API routes - hybrid search across document chunks.
"""
from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import SearchRequest, SearchResponse, SearchResult, ErrorResponse
from app.db.session import get_db
from app.db.repositories import DocumentChunkRepository
from app.rag.retrieve import hybrid_search
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.post(
    "/search",
    response_model=SearchResponse,
    summary="Hybrid search",
    description="Search documents using hybrid dense + sparse vector search",
)
async def search_documents(
    request: SearchRequest,
    db: AsyncSession = Depends(get_db),
):
    """Perform hybrid search across document chunks."""
    import time
    start_time = time.perf_counter()

    try:
        results = await hybrid_search(
            db=db,
            query=request.query,
            top_k=request.top_k,
            filter_documents=request.filter_documents,
            filter_modalities=request.filter_modalities,
            score_threshold=request.score_threshold,
            use_mmr=request.use_mmr,
            mmr_lambda=request.mmr_lambda,
        )

        search_time_ms = (time.perf_counter() - start_time) * 1000

        search_results = [
            SearchResult(
                chunk_id=r["chunk_id"],
                document_id=r["document_id"],
                document_filename=r["document_filename"],
                modality=r["modality"],
                content=r["content"],
                content_markdown=r.get("content_markdown"),
                content_json=r.get("content_json"),
                page_number=r.get("page_number"),
                bbox=r.get("bbox"),
                caption=r.get("caption"),
                score=r["score"],
                metadata=r.get("metadata", {}),
            )
            for r in results
        ]

        logger.info(
            "search_completed",
            query=request.query[:100],
            results_count=len(search_results),
            search_time_ms=round(search_time_ms, 2),
        )

        return SearchResponse(
            query=request.query,
            results=search_results,
            total_results=len(search_results),
            search_time_ms=search_time_ms,
        )

    except Exception as e:
        logger.exception("search_failed", query=request.query[:100], error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Search failed",
        )