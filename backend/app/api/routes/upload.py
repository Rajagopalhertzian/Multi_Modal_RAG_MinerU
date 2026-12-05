"""
Upload API routes - handle document upload via presigned URLs.
"""
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import (
    UploadInitRequest,
    UploadInitResponse,
    UploadCompleteRequest,
    DocumentResponse,
    ErrorResponse,
)
from app.db.session import get_db
from app.db.repositories import DocumentRepository
from app.db.models import Document, DocumentStatus
from app.storage.s3 import get_s3_client, generate_presigned_urls, complete_multipart_upload
from app.jobs.queue import enqueue_ingest_job
from app.config import get_settings
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()
settings = get_settings()


@router.post(
    "/upload/init",
    response_model=UploadInitResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Initialize multipart upload",
    description="Get presigned URLs for multipart upload of a document",
)
async def init_upload(
    request: UploadInitRequest,
    db: AsyncSession = Depends(get_db),
):
    """Initialize multipart upload for a document."""
    doc_repo = DocumentRepository(db)
    s3_client = get_s3_client()

    # Create document record
    doc_id = uuid.uuid4()
    s3_key_raw = f"raw/{doc_id}/{request.filename}"

    document = Document(
        id=doc_id,
        filename=request.filename,
        original_filename=request.filename,
        content_type=request.content_type,
        file_size=request.file_size,
        s3_key_raw=s3_key_raw,
        status=DocumentStatus.UPLOADING,
    )

    await doc_repo.create(document)

    # Generate presigned URLs for multipart upload
    # Calculate number of parts (5MB per part)
    part_size = 5 * 1024 * 1024
    num_parts = max(1, (request.file_size + part_size - 1) // part_size)

    presigned_urls, upload_id = await generate_presigned_urls(
        s3_client,
        settings.s3_bucket_raw,
        s3_key_raw,
        num_parts,
    )

    logger.info(
        "upload_initialized",
        document_id=str(doc_id),
        filename=request.filename,
        num_parts=num_parts,
    )

    return UploadInitResponse(
        document_id=doc_id,
        upload_id=upload_id,
        presigned_urls=presigned_urls,
        expires_in=3600,
    )


@router.post(
    "/upload/complete",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
    summary="Complete multipart upload",
    description="Complete the multipart upload and enqueue ingest job",
)
async def complete_upload(
    request: UploadCompleteRequest,
    db: AsyncSession = Depends(get_db),
):
    """Complete multipart upload and start document processing."""
    doc_repo = DocumentRepository(db)
    s3_client = get_s3_client()

    # Get document by upload ID (stored in metadata or we need to track it)
    # For simplicity, we'll assume the document_id is passed in parts or we track it
    # In production, you'd store upload_id -> document_id mapping
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Complete upload endpoint needs upload_id tracking implementation",
    )


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload document (simple)",
    description="Upload a document directly (for files < 10MB)",
)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload a document directly (simple upload for small files)."""
    doc_repo = DocumentRepository(db)
    s3_client = get_s3_client()

    # Validate file
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required",
        )

    allowed_types = {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
        "image/tiff",
    }
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file.content_type}",
        )

    # Read file content
    content = await file.read()
    file_size = len(content)

    if file_size > 10 * 1024 * 1024:  # 10MB limit for simple upload
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File too large for simple upload. Use multipart upload.",
        )

    # Create document record
    doc_id = uuid.uuid4()
    s3_key_raw = f"raw/{doc_id}/{file.filename}"

    document = Document(
        id=doc_id,
        filename=file.filename,
        original_filename=file.filename,
        content_type=file.content_type,
        file_size=file_size,
        s3_key_raw=s3_key_raw,
        status=DocumentStatus.UPLOADED,
    )

    await doc_repo.create(document)

    # Upload to S3
    await s3_client.put_object(
        Bucket=settings.s3_bucket_raw,
        Key=s3_key_raw,
        Body=content,
        ContentType=file.content_type,
    )

    # Enqueue ingest job
    await enqueue_ingest_job(db, doc_id, s3_key_raw)

    # Update status
    await doc_repo.update_status(doc_id, DocumentStatus.PARSING)

    logger.info(
        "document_uploaded",
        document_id=str(doc_id),
        filename=file.filename,
        size=file_size,
    )

    return DocumentResponse.model_validate(document)