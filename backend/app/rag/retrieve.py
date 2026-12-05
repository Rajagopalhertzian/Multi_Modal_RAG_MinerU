"""
Hybrid retrieval for RAG - dense + sparse search with MMR.
"""
from typing import List, Dict, Any, Optional, Set
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.embeddings.provider import get_embedding_provider
from app.vectorstore.qdrant import (
    search_hybrid,
    search_dense_only,
    build_filter,
    get_qdrant_client,
)
from app.vectorstore.schema import Modality, PayloadField
from app.db.session import get_db_context
from app.db.repositories import DocumentChunkRepository, DocumentRepository
from app.db.models import Document
from app.config import get_settings
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


async def hybrid_search(
    db: AsyncSession,
    query: str,
    top_k: int = 10,
    filter_documents: Optional[List[UUID]] = None,
    filter_modalities: Optional[List[str]] = None,
    score_threshold: float = 0.0,
    use_mmr: bool = True,
    mmr_lambda: float = 0.5,
    page_range: Optional[tuple] = None,
) -> List[Dict[str, Any]]:
    """
    Perform hybrid search (dense + sparse) with optional MMR diversification.
    """
    # Get embedding provider
    embedder = get_embedding_provider()

    # Generate query embeddings
    query_result = await embedder.embed_texts([query])
    query_dense = query_result.embeddings[0]
    query_sparse = query_result.sparse_embeddings[0] if query_result.sparse_embeddings else None

    # Build filter
    filter_conditions = await build_filter(
        document_ids=filter_documents,
        modalities=filter_modalities,
        page_range=page_range,
    )

    # Search
    if query_sparse and embedder.supports_sparse:
        results = await search_hybrid(
            collection_name=settings.qdrant_collection,
            query_vector=query_dense,
            query_sparse=query_sparse,
            top_k=top_k * 2 if use_mmr else top_k,  # Get more for MMR
            filter_conditions=filter_conditions,
            score_threshold=score_threshold,
        )
    else:
        results = await search_dense_only(
            collection_name=settings.qdrant_collection,
            query_vector=query_dense,
            top_k=top_k * 2 if use_mmr else top_k,
            filter_conditions=filter_conditions,
            score_threshold=score_threshold,
        )

    if not results:
        return []

    # Apply MMR diversification if requested
    if use_mmr and len(results) > top_k:
        results = apply_mmr(results, query_dense, top_k, mmr_lambda)

    # Enrich with document info
    enriched_results = await enrich_results(db, results[:top_k])

    return enriched_results


def apply_mmr(
    results: List[Dict[str, Any]],
    query_vector: List[float],
    top_k: int,
    lambda_param: float = 0.5,
) -> List[Dict[str, Any]]:
    """
    Maximal Marginal Relevance for result diversification.
    Balances relevance to query vs. diversity among results.
    """
    import numpy as np

    if len(results) <= top_k:
        return results

    # Extract vectors (we'd need to fetch them from Qdrant)
    # For now, use a simplified version based on payload similarity
    # In production, fetch vectors and compute cosine similarity

    selected = []
    remaining = list(results)

    # Start with highest scoring result
    selected.append(remaining.pop(0))

    while len(selected) < top_k and remaining:
        best_score = -1
        best_idx = -1

        for i, candidate in enumerate(remaining):
            # Relevance score (normalized)
            relevance = candidate["score"]

            # Diversity score (simplified - based on modality/page difference)
            diversity = compute_diversity(candidate, selected)

            # MMR score
            mmr_score = lambda_param * relevance + (1 - lambda_param) * diversity

            if mmr_score > best_score:
                best_score = mmr_score
                best_idx = i

        if best_idx >= 0:
            selected.append(remaining.pop(best_idx))
        else:
            break

    return selected


def compute_diversity(candidate: Dict, selected: List[Dict]) -> float:
    """Compute diversity score based on modality and page."""
    if not selected:
        return 1.0

    cand_modality = candidate.get("payload", {}).get("modality", "")
    cand_page = candidate.get("payload", {}).get("page_number", 0)

    max_diversity = 0.0
    for sel in selected:
        sel_modality = sel.get("payload", {}).get("modality", "")
        sel_page = sel.get("payload", {}).get("page_number", 0)

        # Different modality = more diverse
        modality_diff = 1.0 if cand_modality != sel_modality else 0.0

        # Different page = more diverse
        page_diff = min(abs(cand_page - sel_page) / 10.0, 1.0) if cand_page and sel_page else 0.5

        diversity = (modality_diff + page_diff) / 2.0
        max_diversity = max(max_diversity, diversity)

    return max_diversity


async def enrich_results(
    db: AsyncSession,
    results: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Enrich search results with document metadata."""
    if not results:
        return []

    # Collect document IDs
    doc_ids = set()
    for r in results:
        payload = r.get("payload", {})
        doc_id = payload.get("document_id")
        if doc_id:
            doc_ids.add(UUID(doc_id))

    # Fetch documents
    doc_repo = DocumentRepository(db)
    documents = {}
    for doc_id in doc_ids:
        doc = await doc_repo.get_by_id(doc_id)
        if doc:
            documents[str(doc_id)] = doc

    # Enrich results
    enriched = []
    for r in results:
        payload = r.get("payload", {})
        doc_id = payload.get("document_id")
        document = documents.get(doc_id, None)

        enriched.append({
            "chunk_id": payload.get("chunk_id"),
            "document_id": doc_id,
            "document_filename": document.filename if document else "Unknown",
            "modality": payload.get("modality"),
            "content": payload.get("content", ""),
            "content_markdown": payload.get("content_markdown"),
            "content_json": payload.get("content_json"),
            "page_number": payload.get("page_number"),
            "bbox": payload.get("bbox"),
            "caption": payload.get("caption"),
            "score": r["score"],
            "metadata": payload.get("metadata", {}),
        })

    return enriched


async def search_by_modality(
    db: AsyncSession,
    query: str,
    modality: str,
    top_k: int = 5,
    filter_documents: Optional[List[UUID]] = None,
) -> List[Dict[str, Any]]:
    """Search for specific modality."""
    return await hybrid_search(
        db=db,
        query=query,
        top_k=top_k,
        filter_documents=filter_documents,
        filter_modalities=[modality],
    )


async def get_chunk_by_id(db: AsyncSession, chunk_id: UUID) -> Optional[Dict[str, Any]]:
    """Get single chunk by ID."""
    chunk_repo = DocumentChunkRepository(db)
    chunk = await chunk_repo.get_by_id(chunk_id)

    if not chunk:
        return None

    return {
        "chunk_id": str(chunk.id),
        "document_id": str(chunk.document_id),
        "modality": chunk.modality,
        "content": chunk.content,
        "content_markdown": chunk.content_markdown,
        "content_json": chunk.content_json,
        "page_number": chunk.page_number,
        "bbox": chunk.bbox,
        "caption": chunk.caption,
        "metadata": chunk.metadata,
    }