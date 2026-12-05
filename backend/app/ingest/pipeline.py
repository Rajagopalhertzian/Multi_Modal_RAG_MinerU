"""
Document ingest pipeline - orchestrates the full processing workflow.
"""
import asyncio
import uuid
from typing import List, Optional
from pathlib import Path
from datetime import datetime

from app.config import get_settings
from app.storage.s3 import get_s3_client, get_file_bytes
from app.parsing.mineru import get_mineru_parser, ParsedBlock
from app.parsing.chunking import chunk_document, DocumentChunk
from app.parsing.vlm import generate_captions_for_chunks
from app.embeddings.provider import get_embedding_provider, EmbeddingResult
from app.vectorstore.qdrant import (
    get_qdrant_client,
    upsert_points,
    init_collection,
    PointStruct,
)
from app.vectorstore.schema import ChunkPayload, Modality
from app.db.session import get_db_context
from app.db.repositories import DocumentRepository, DocumentChunkRepository, IngestJobRepository
from app.db.models import Document, DocumentStatus, IngestJobStatus
from app.jobs.queue import WorkerHeartbeat
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


class IngestPipeline:
    """Orchestrates document ingestion: parse -> chunk -> caption -> embed -> index."""

    def __init__(self, worker_id: str):
        self.worker_id = worker_id
        self.mineru = get_mineru_parser()
        self.embedder = get_embedding_provider()
        self.qdrant = get_qdrant_client()

    async def process_document(
        self,
        document_id: uuid.UUID,
        s3_key_raw: str,
    ) -> bool:
        """Process a single document through the full pipeline."""
        async with get_db_context() as db:
            doc_repo = DocumentRepository(db)
            chunk_repo = DocumentChunkRepository(db)
            job_repo = IngestJobRepository(db)

            # Get document
            document = await doc_repo.get_by_id(document_id)
            if not document:
                logger.error("document_not_found", document_id=str(document_id))
                return False

            # Get or create ingest job
            jobs = await job_repo.get_by_document(document_id)
            job = jobs[0] if jobs else None

            if not job:
                job = await job_repo.create(
                    IngestJob(
                        document_id=document_id,
                        status=IngestJobStatus.PROCESSING,
                        worker_id=self.worker_id,
                        started_at=datetime.utcnow(),
                    )
                )

            # Update job status
            await job_repo.update_status(job.id, IngestJobStatus.PROCESSING, current_stage="downloading", progress=5)

            try:
                # Stage 1: Download file from S3
                await job_repo.update_status(job.id, IngestJobStatus.PROCESSING, current_stage="downloading", progress=10)
                s3_client = get_s3_client()
                file_bytes = await get_file_bytes(s3_client, settings.s3_bucket_raw, s3_key_raw)

                # Stage 2: Parse with MinerU
                await job_repo.update_status(job.id, IngestJobStatus.PROCESSING, current_stage="parsing", progress=20)
                blocks = await self.mineru.parse_document(
                    file_bytes=file_bytes,
                    filename=document.filename,
                    content_type=document.content_type,
                )
                logger.info("mineru_parsing_complete", document_id=str(document_id), blocks=len(blocks))

                # Stage 3: Chunk by modality
                await job_repo.update_status(job.id, IngestJobStatus.PROCESSING, current_stage="chunking", progress=40)
                chunks = chunk_document(blocks, str(document_id))
                logger.info("chunking_complete", document_id=str(document_id), chunks=len(chunks))

                # Stage 4: Generate captions for visual content
                await job_repo.update_status(job.id, IngestJobStatus.PROCESSING, current_stage="captioning", progress=55)
                chunks = await generate_captions_for_chunks(chunks, str(document_id))
                logger.info("captioning_complete", document_id=str(document_id))

                # Stage 5: Generate embeddings
                await job_repo.update_status(job.id, IngestJobStatus.PROCESSING, current_stage="embedding", progress=70)
                texts = [c.content for c in chunks]
                embedding_result = await self.embedder.embed_texts(texts)
                logger.info("embedding_complete", document_id=str(document_id), chunks=len(embedding_result.embeddings))

                # Stage 6: Index in Qdrant
                await job_repo.update_status(job.id, IngestJobStatus.PROCESSING, current_stage="indexing", progress=85)
                await self._index_chunks(
                    db=db,
                    chunks=chunks,
                    embeddings=embedding_result.embeddings,
                    sparse_embeddings=embedding_result.sparse_embeddings,
                )
                logger.info("indexing_complete", document_id=str(document_id))

                # Update document with parsed info
                await doc_repo.update_parsed_info(
                    document_id,
                    s3_key_parsed=f"parsed/{document_id}/",
                    page_count=max((b.page_number for b in blocks), default=1),
                )

                # Mark job complete
                await job_repo.update_status(job.id, IngestJobStatus.COMPLETED, progress=100)
                await doc_repo.update_status(document_id, DocumentStatus.COMPLETED)

                logger.info("ingest_pipeline_complete", document_id=str(document_id))
                return True

            except Exception as e:
                logger.exception("ingest_pipeline_failed", document_id=str(document_id), error=str(e))
                await job_repo.update_status(
                    job.id,
                    IngestJobStatus.FAILED,
                    error_message=str(e),
                )
                await doc_repo.update_status(document_id, DocumentStatus.FAILED, error_message=str(e))
                return False

    async def _index_chunks(
        self,
        db,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]],
        sparse_embeddings: Optional[List[Dict]] = None,
    ):
        """Index chunks in Qdrant and save to database."""
        chunk_repo = DocumentChunkRepository(db)

        # Create Qdrant points
        points = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            # Build payload
            payload = ChunkPayload(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                content=chunk.content,
                content_markdown=chunk.content_markdown,
                content_json=chunk.content_json,
                modality=chunk.modality,
                page_number=chunk.page_number,
                bbox=chunk.bbox,
                caption=chunk.caption,
                caption_model=chunk.metadata.get("caption_model"),
                embedding_model=settings.embed_model,
                metadata=chunk.metadata,
            ).model_dump()

            # Create point
            sparse_vec = None
            if sparse_embeddings and i < len(sparse_embeddings):
                sparse_vec = sparse_embeddings[i]

            point = PointStruct(
                id=chunk.chunk_id,
                vector={
                    "dense": embedding,
                    **({"sparse": sparse_vec} if sparse_vec else {}),
                },
                payload=payload,
            )
            points.append(point)

            # Save chunk to database
            db_chunk = await chunk_repo.create_bulk([chunk])
            # Update with vector ID
            await chunk_repo.update_vector_id(db_chunk[0].id, chunk.chunk_id)

        # Upsert to Qdrant
        await upsert_points(settings.qdrant_collection, points)

    async def retry_failed_job(self, job_id: uuid.UUID) -> bool:
        """Retry a failed ingest job."""
        async with get_db_context() as db:
            job_repo = IngestJobRepository(db)
            job = await job_repo.get_by_id(job_id)

            if not job or job.status != IngestJobStatus.FAILED:
                return False

            if job.retry_count >= settings.max_ingest_retries:
                await job_repo.update_status(job_id, IngestJobStatus.DEAD_LETTER)
                return False

            # Increment retry count
            await job_repo.increment_retry(job_id)

            # Reset document status
            doc_repo = DocumentRepository(db)
            await doc_repo.update_status(job.document_id, DocumentStatus.PARSING)

            # Re-process
            return await self.process_document(job.document_id, job.document.s3_key_raw)


async def run_worker(worker_id: str):
    """Main worker loop - process jobs from queue."""
    from app.jobs.queue import receive_messages, delete_message, change_visibility, send_to_dlq, WorkerHeartbeat

    pipeline = IngestPipeline(worker_id)
    logger.info("worker_started", worker_id=worker_id)

    # Ensure collection exists
    await init_collection()

    while True:
        try:
            # Receive messages
            messages = await receive_messages(max_messages=1, wait_time=20)

            for msg in messages:
                receipt_handle = msg["ReceiptHandle"]
                message_body = msg["Body"]

                # Start heartbeat
                heartbeat = WorkerHeartbeat(receipt_handle, settings.worker_heartbeat_interval)
                await heartbeat.start()

                try:
                    # Parse message
                    import json
                    data = json.loads(message_body)
                    document_id = uuid.UUID(data["document_id"])
                    s3_key_raw = data["s3_key_raw"]

                    logger.info("processing_job", worker_id=worker_id, document_id=str(document_id))

                    # Process document
                    success = await pipeline.process_document(document_id, s3_key_raw)

                    if success:
                        await delete_message(receipt_handle)
                        logger.info("job_completed", document_id=str(document_id))
                    else:
                        # Job failed, will be retried via visibility timeout
                        logger.warning("job_failed", document_id=str(document_id))

                except Exception as e:
                    logger.exception("job_processing_error", error=str(e))
                    # Send to DLQ after max retries
                    # (handled by pipeline retry logic)

                finally:
                    await heartbeat.stop()

        except asyncio.CancelledError:
            logger.info("worker_shutdown", worker_id=worker_id)
            break
        except Exception as e:
            logger.exception("worker_loop_error", error=str(e))
            await asyncio.sleep(5)  # Back off on error