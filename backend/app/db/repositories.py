"""
Repository layer for data access.
Provides clean abstraction over database operations.
"""
from typing import Optional, List, Sequence
from uuid import UUID
from datetime import datetime
from sqlalchemy import select, func, update, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import (
    Document,
    DocumentChunk,
    IngestJob,
    Collection,
    DocumentStatus,
    IngestJobStatus,
    ModalityType,
)


class DocumentRepository:
    """Repository for Document operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, document: Document) -> Document:
        """Create a new document."""
        self.session.add(document)
        await self.session.flush()
        await self.session.refresh(document)
        return document

    async def get_by_id(self, doc_id: UUID) -> Optional[Document]:
        """Get document by ID."""
        stmt = select(Document).where(Document.id == doc_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_with_chunks(self, doc_id: UUID) -> Optional[Document]:
        """Get document with chunks loaded."""
        stmt = (
            select(Document)
            .options(selectinload(Document.chunks))
            .where(Document.id == doc_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self,
        skip: int = 0,
        limit: int = 50,
        status: Optional[DocumentStatus] = None,
    ) -> Sequence[Document]:
        """List documents with pagination."""
        stmt = select(Document).order_by(Document.created_at.desc()).offset(skip).limit(limit)
        if status:
            stmt = stmt.where(Document.status == status)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count(self, status: Optional[DocumentStatus] = None) -> int:
        """Count documents."""
        stmt = select(func.count(Document.id))
        if status:
            stmt = stmt.where(Document.status == status)
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def update_status(
        self,
        doc_id: UUID,
        status: DocumentStatus,
        error_message: Optional[str] = None,
    ) -> Optional[Document]:
        """Update document status."""
        values = {"status": status, "updated_at": func.now()}
        if status == DocumentStatus.COMPLETED:
            values["completed_at"] = func.now()
        if error_message:
            values["error_message"] = error_message

        stmt = (
            update(Document)
            .where(Document.id == doc_id)
            .values(**values)
            .returning(Document)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_parsed_info(
        self,
        doc_id: UUID,
        s3_key_parsed: str,
        page_count: int,
        language: Optional[str] = None,
    ) -> Optional[Document]:
        """Update document with parsed information."""
        stmt = (
            update(Document)
            .where(Document.id == doc_id)
            .values(
                s3_key_parsed=s3_key_parsed,
                page_count=page_count,
                language=language,
                updated_at=func.now(),
            )
            .returning(Document)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def delete(self, doc_id: UUID) -> bool:
        """Delete a document (cascades to chunks and jobs)."""
        stmt = delete(Document).where(Document.id == doc_id)
        result = await self.session.execute(stmt)
        return result.rowcount > 0


class DocumentChunkRepository:
    """Repository for DocumentChunk operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_bulk(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """Create multiple chunks."""
        self.session.add_all(chunks)
        await self.session.flush()
        for chunk in chunks:
            await self.session.refresh(chunk)
        return chunks

    async def get_by_id(self, chunk_id: UUID) -> Optional[DocumentChunk]:
        """Get chunk by ID."""
        stmt = select(DocumentChunk).where(DocumentChunk.id == chunk_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_document(
        self,
        doc_id: UUID,
        modality: Optional[ModalityType] = None,
    ) -> Sequence[DocumentChunk]:
        """Get chunks for a document."""
        stmt = select(DocumentChunk).where(DocumentChunk.document_id == doc_id)
        if modality:
            stmt = stmt.where(DocumentChunk.modality == modality)
        stmt = stmt.order_by(DocumentChunk.chunk_index)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_vector_ids(self, vector_ids: List[str]) -> Sequence[DocumentChunk]:
        """Get chunks by Qdrant vector IDs."""
        if not vector_ids:
            return []
        stmt = select(DocumentChunk).where(DocumentChunk.vector_id.in_(vector_ids))
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update_vector_id(self, chunk_id: UUID, vector_id: str) -> Optional[DocumentChunk]:
        """Update chunk's Qdrant vector ID."""
        stmt = (
            update(DocumentChunk)
            .where(DocumentChunk.id == chunk_id)
            .values(vector_id=vector_id, updated_at=func.now())
            .returning(DocumentChunk)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_caption(
        self,
        chunk_id: UUID,
        caption: str,
        caption_model: str,
    ) -> Optional[DocumentChunk]:
        """Update chunk caption."""
        stmt = (
            update(DocumentChunk)
            .where(DocumentChunk.id == chunk_id)
            .values(caption=caption, caption_model=caption_model, updated_at=func.now())
            .returning(DocumentChunk)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_by_document(self, doc_id: UUID) -> int:
        """Delete all chunks for a document."""
        stmt = delete(DocumentChunk).where(DocumentChunk.document_id == doc_id)
        result = await self.session.execute(stmt)
        return result.rowcount


class IngestJobRepository:
    """Repository for IngestJob operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, job: IngestJob) -> IngestJob:
        """Create a new ingest job."""
        self.session.add(job)
        await self.session.flush()
        await self.session.refresh(job)
        return job

    async def get_by_id(self, job_id: UUID) -> Optional[IngestJob]:
        """Get job by ID."""
        stmt = select(IngestJob).where(IngestJob.id == job_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_sqs_message_id(self, message_id: str) -> Optional[IngestJob]:
        """Get job by SQS message ID."""
        stmt = select(IngestJob).where(IngestJob.sqs_message_id == message_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_pending_jobs(self, limit: int = 10) -> Sequence[IngestJob]:
        """Get pending jobs for worker processing."""
        stmt = (
            select(IngestJob)
            .where(IngestJob.status == IngestJobStatus.PENDING)
            .order_by(IngestJob.created_at)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_document(self, doc_id: UUID) -> Sequence[IngestJob]:
        """Get all jobs for a document."""
        stmt = (
            select(IngestJob)
            .where(IngestJob.document_id == doc_id)
            .order_by(IngestJob.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update_status(
        self,
        job_id: UUID,
        status: IngestJobStatus,
        current_stage: Optional[str] = None,
        progress: Optional[int] = None,
        error_message: Optional[str] = None,
        worker_id: Optional[str] = None,
    ) -> Optional[IngestJob]:
        """Update job status."""
        values = {"status": status, "updated_at": func.now()}
        if current_stage:
            values["current_stage"] = current_stage
        if progress is not None:
            values["progress"] = progress
        if error_message:
            values["error_message"] = error_message
        if worker_id:
            values["worker_id"] = worker_id
        if status == IngestJobStatus.PROCESSING and not values.get("started_at"):
            values["started_at"] = func.now()
        if status in (IngestJobStatus.COMPLETED, IngestJobStatus.FAILED, IngestJobStatus.DEAD_LETTER):
            values["completed_at"] = func.now()

        stmt = (
            update(IngestJob)
            .where(IngestJob.id == job_id)
            .values(**values)
            .returning(IngestJob)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def increment_retry(self, job_id: UUID) -> Optional[IngestJob]:
        """Increment retry count."""
        stmt = (
            update(IngestJob)
            .where(IngestJob.id == job_id)
            .values(retry_count=IngestJob.retry_count + 1, updated_at=func.now())
            .returning(IngestJob)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class CollectionRepository:
    """Repository for Collection operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, collection: Collection) -> Collection:
        """Create a new collection."""
        self.session.add(collection)
        await self.session.flush()
        await self.session.refresh(collection)
        return collection

    async def get_by_id(self, collection_id: UUID) -> Optional[Collection]:
        """Get collection by ID."""
        stmt = select(Collection).where(Collection.id == collection_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str) -> Optional[Collection]:
        """Get collection by name."""
        stmt = select(Collection).where(Collection.name == name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_default(self) -> Optional[Collection]:
        """Get default collection."""
        stmt = select(Collection).where(Collection.is_default == True)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(self, skip: int = 0, limit: int = 50) -> Sequence[Collection]:
        """List collections."""
        stmt = select(Collection).order_by(Collection.created_at.desc()).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()