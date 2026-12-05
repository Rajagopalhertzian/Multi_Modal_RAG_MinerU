"""
Documents API routes - list, get, delete documents.
"""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import (
    DocumentResponse,
    DocumentListResponse,
    SuccessResponse,
    ErrorResponse,
)
from app.db.session import get_db
from app.db.repositories import DocumentRepository, DocumentChunkRepository
from app.db.models import Document, DocumentStatus
from app.storage.s3 import get_s3_client
from app.vectorstore.qdrant import get_qdrant_client
from app.config import get_settings
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()
settings = get_settings()


@router.get(
    "/documents",
    response_model=DocumentListResponse,
    summary="List documents",
    description="Get paginated list of documents with optional status filter",
)
async def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = Query(None, pattern="^(pending|uploading|uploaded|parsing|chunking|captioning|embedding|indexing|completed|failed)$"),
    db: AsyncSession = Depends(get_db),
):
    """List documents with pagination."""
    doc_repo = DocumentRepository(db)

    doc_status = DocumentStatus(status) if status else None
    documents = await doc_repo.list(skip=skip, limit=limit, status=doc_status)
    total = await doc_repo.count(status=doc_status)

    return DocumentListResponse(
        items=[DocumentResponse.model_validate(doc) for doc in documents],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/documents/{doc_id}",
    response_model=DocumentResponse,
    summary="Get document",
    description="Get document details by ID",
)
async def get_document(
    doc_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get document by ID."""
    doc_repo = DocumentRepository(db)
    document = await doc_repo.get_by_id(doc_id)

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return DocumentResponse.model_validate(document)


@router.delete(
    "/documents/{doc_id}",
    response_model=SuccessResponse,
    summary="Delete document",
    description="Delete document and all associated data (chunks, vectors, jobs)",
)
async def delete_document(
    doc_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete document and all associated data."""
    doc_repo = DocumentRepository(db)
    chunk_repo = DocumentChunkRepository(db)

    document = await doc_repo.get_by_id(doc_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Delete from Qdrant
    qdrant = get_qdrant_client()
    chunks = await chunk_repo.get_by_document(doc_id)
    vector_ids = [c.vector_id for c in chunks if c.vector_id]
    if vector_ids:
        await qdrant.delete_vectors(settings.qdrant_collection, vector_ids)

    # Delete from S3
    s3_client = get_s3_client()
    await s3_client.delete_object(Bucket=settings.s3_bucket_raw, Key=document.s3_key_raw)
    if document.s3_key_parsed:
        await s3_client.delete_object(Bucket=settings.s3_bucket_parsed, Key=document.s3_key_parsed)

    # Delete from database (cascades to chunks and jobs)
    await doc_repo.delete(doc_id)

    logger.info("document_deleted", document_id=str(doc_id))

    return SuccessResponse(message="Document deleted successfully")


@router.get(
    "/documents/{doc_id}/status",
    response_model=DocumentResponse,
    summary="Get document processing status",
    description="Get current processing status of a document",
)
async def get_document_status(
    doc_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get document processing status."""
    doc_repo = DocumentRepository(db)
    document = await doc_repo.get_by_id_with_chunks(doc_id)

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return DocumentResponse.model_validate(document)