"""
Qdrant vector store client with hybrid search support.
"""
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from uuid import UUID
import asyncio

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    SparseVectorParams,
    SparseIndexParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    MatchAny,
    Range,
    SearchRequest,
    FusionQuery,
    Fusion,
    Prefetch,
)
from qdrant_client.http.exceptions import UnexpectedResponse

from app.config import get_settings
from app.vectorstore.schema import ChunkPayload
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


# Client cache
_client = None


def get_qdrant_client() -> AsyncQdrantClient:
    """Get or create Qdrant client."""
    global _client
    if _client is None:
        _client = AsyncQdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
            timeout=30,
        )
    return _client


async def init_collection(
    collection_name: Optional[str] = None,
    vector_size: Optional[int] = None,
    distance: str = "Cosine",
    recreate: bool = False,
) -> bool:
    """Initialize Qdrant collection with hybrid search support."""
    client = get_qdrant_client()
    name = collection_name or settings.qdrant_collection
    size = vector_size or settings.qdrant_vector_size

    try:
        # Check if collection exists
        collections = await client.get_collections()
        exists = any(c.name == name for c in collections.collections)

        if exists and recreate:
            await client.delete_collection(name)
            exists = False

        if not exists:
            # Create collection with dense + sparse vectors
            await client.create_collection(
                collection_name=name,
                vectors_config={
                    "dense": VectorParams(
                        size=size,
                        distance=Distance[distance.upper()],
                        hnsw_config={
                            "m": settings.qdrant_hnsw_m,
                            "ef_construct": settings.qdrant_ef_construct,
                        },
                    ),
                },
                sparse_vectors_config={
                    "sparse": SparseVectorParams(
                        index=SparseIndexParams(
                            on_disk=False,
                        ),
                    ),
                },
            )
            logger.info("collection_created", collection=name, vector_size=size)
        else:
            logger.info("collection_exists", collection=name)

        return True

    except UnexpectedResponse as e:
        logger.exception("collection_init_failed", collection=name, error=str(e))
        raise


async def upsert_points(
    collection_name: str,
    points: List[PointStruct],
    batch_size: int = 100,
) -> bool:
    """Upsert points in batches."""
    client = get_qdrant_client()

    for i in range(0, len(points), batch_size):
        batch = points[i:i + batch_size]
        try:
            await client.upsert(
                collection_name=collection_name,
                points=batch,
                wait=True,
            )
        except Exception as e:
            logger.exception("upsert_failed", batch_start=i, error=str(e))
            raise

    return True


async def delete_vectors(collection_name: str, vector_ids: List[str]) -> bool:
    """Delete vectors by IDs."""
    client = get_qdrant_client()

    try:
        await client.delete(
            collection_name=collection_name,
            points_selector=vector_ids,
            wait=True,
        )
        return True
    except Exception as e:
        logger.exception("delete_vectors_failed", error=str(e))
        raise


async def search_hybrid(
    collection_name: str,
    query_vector: List[float],
    query_sparse: Optional[Dict] = None,
    top_k: int = 10,
    filter_conditions: Optional[Filter] = None,
    score_threshold: float = 0.0,
) -> List[Dict[str, Any]]:
    """Hybrid search: dense + sparse (BM25)."""
    client = get_qdrant_client()

    # Build prefetch for dense
    prefetch = [
        Prefetch(
            query=query_vector,
            using="dense",
            limit=top_k * 2,
            filter=filter_conditions,
        ),
    ]

    # Add sparse prefetch if available
    if query_sparse:
        prefetch.append(
            Prefetch(
                query=query_sparse,
                using="sparse",
                limit=top_k * 2,
                filter=filter_conditions,
            )
        )

    # Fusion query (RRF - Reciprocal Rank Fusion)
    fusion_query = FusionQuery(
        fusion=Fusion.RRF,
        prefetch=prefetch,
        limit=top_k,
    )

    try:
        response = await client.query_points(
            collection_name=collection_name,
            query=fusion_query,
            score_threshold=score_threshold,
            with_payload=True,
            with_vectors=False,
        )

        results = []
        for point in response.points:
            results.append({
                "id": point.id,
                "score": point.score,
                "payload": point.payload,
                "vector": point.vector,
            })

        return results

    except Exception as e:
        logger.exception("hybrid_search_failed", error=str(e))
        raise


async def search_dense_only(
    collection_name: str,
    query_vector: List[float],
    top_k: int = 10,
    filter_conditions: Optional[Filter] = None,
    score_threshold: float = 0.0,
) -> List[Dict[str, Any]]:
    """Dense vector search only."""
    client = get_qdrant_client()

    try:
        response = await client.search(
            collection_name=collection_name,
            query_vector=("dense", query_vector),
            query_filter=filter_conditions,
            limit=top_k,
            score_threshold=score_threshold,
            with_payload=True,
            with_vectors=False,
        )

        results = []
        for point in response:
            results.append({
                "id": point.id,
                "score": point.score,
                "payload": point.payload,
            })

        return results

    except Exception as e:
        logger.exception("dense_search_failed", error=str(e))
        raise


async def build_filter(
    document_ids: Optional[List[UUID]] = None,
    modalities: Optional[List[str]] = None,
    page_range: Optional[Tuple[int, int]] = None,
) -> Optional[Filter]:
    """Build Qdrant filter from conditions."""
    conditions = []

    if document_ids:
        conditions.append(
            FieldCondition(
                key="document_id",
                match=MatchAny(any=[str(d) for d in document_ids]),
            )
        )

    if modalities:
        conditions.append(
            FieldCondition(
                key="modality",
                match=MatchAny(any=modalities),
            )
        )

    if page_range:
        conditions.append(
            FieldCondition(
                key="page_number",
                range=Range(
                    gte=page_range[0],
                    lte=page_range[1],
                ),
            )
        )

    if not conditions:
        return None

    return Filter(must=conditions)


async def get_collection_info(collection_name: Optional[str] = None) -> Dict[str, Any]:
    """Get collection information."""
    client = get_qdrant_client()
    name = collection_name or settings.qdrant_collection

    try:
        info = await client.get_collection(name)
        return {
            "name": name,
            "vectors_count": info.vectors_count,
            "points_count": info.points_count,
            "segments_count": info.segments_count,
            "status": info.status,
            "config": {
                "params": info.config.params.dict() if info.config.params else None,
            },
        }
    except Exception as e:
        logger.exception("get_collection_info_failed", error=str(e))
        raise


async def scroll_points(
    collection_name: str,
    filter_conditions: Optional[Filter] = None,
    limit: int = 100,
    offset: Optional[int] = None,
) -> Tuple[List[Dict], Optional[str]]:
    """Scroll through points with pagination."""
    client = get_qdrant_client()

    try:
        response = await client.scroll(
            collection_name=collection_name,
            scroll_filter=filter_conditions,
            limit=limit,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )

        points = []
        for point in response[0]:
            points.append({
                "id": point.id,
                "payload": point.payload,
            })

        next_offset = response[1]
        return points, next_offset

    except Exception as e:
        logger.exception("scroll_points_failed", error=str(e))
        raise