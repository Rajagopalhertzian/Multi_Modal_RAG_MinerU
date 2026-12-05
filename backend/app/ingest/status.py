"""
Ingest job status tracking.
"""
from typing import Optional, List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.models import IngestJob, IngestJobStatus
from app.db.repositories import IngestJobRepository
import structlog

logger = structlog.get_logger(__name__)


class IngestStatusService:
    """Service for tracking ingest job status."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.job_repo = IngestJobRepository(session)

    async def get_job_status(self, job_id: UUID) -> Optional[IngestJob]:
        """Get job by ID."""
        return await self.job_repo.get_by_id(job_id)

    async def get_document_jobs(self, document_id: UUID) -> List[IngestJob]:
        """Get all jobs for a document."""
        return await self.job_repo.get_by_document(document_id)

    async def get_latest_job(self, document_id: UUID) -> Optional[IngestJob]:
        """Get latest job for a document."""
        jobs = await self.job_repo.get_by_document(document_id)
        return jobs[0] if jobs else None

    async def get_queue_stats(self) -> dict:
        """Get queue statistics."""
        # Count jobs by status
        stmt = select(IngestJobStatus, func.count(IngestJob.id)).group_by(IngestJobStatus)
        result = await self.session.execute(stmt)
        stats = {status.value: count for status, count in result.all()}

        # Add pending count for worker
        pending = await self.job_repo.get_pending_jobs(limit=1000)
        stats["pending_available"] = len(pending)

        return stats

    async def retry_job(self, job_id: UUID) -> bool:
        """Manually retry a failed job."""
        job = await self.job_repo.get_by_id(job_id)
        if not job:
            return False

        if job.status not in (IngestJobStatus.FAILED, IngestJobStatus.DEAD_LETTER):
            return False

        # Reset status to pending
        await self.job_repo.update_status(job_id, IngestJobStatus.PENDING)
        return True