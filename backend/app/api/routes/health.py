"""
Health check API routes.
"""
from datetime import datetime
from typing import Dict, Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.api.schemas import HealthCheckResponse, ReadinessResponse
from app.db.session import get_db
from app.storage.s3 import get_s3_client
from app.vectorstore.qdrant import get_qdrant_client
from app.jobs.queue import get_queue_client
from app.config import get_settings
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()
settings = get_settings()


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    summary="Liveness check",
    description="Check if the service is alive",
)
async def health_check():
    """Liveness probe - service is running."""
    return HealthCheckResponse(
        status="healthy",
        version=settings.app_version,
        timestamp=datetime.utcnow(),
        checks={},
    )


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    summary="Readiness check",
    description="Check if the service is ready to handle requests",
)
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """Readiness probe - all dependencies are available."""
    checks = {}
    all_ready = True

    # Check database
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception as e:
        logger.warning("readiness_check_database_failed", error=str(e))
        checks["database"] = False
        all_ready = False

    # Check S3/MinIO
    try:
        s3_client = get_s3_client()
        await s3_client.head_bucket(Bucket=settings.s3_bucket_raw)
        checks["storage"] = True
    except Exception as e:
        logger.warning("readiness_check_storage_failed", error=str(e))
        checks["storage"] = False
        all_ready = False

    # Check Qdrant
    try:
        qdrant = get_qdrant_client()
        collections = await qdrant.get_collections()
        checks["vector_store"] = True
    except Exception as e:
        logger.warning("readiness_check_qdrant_failed", error=str(e))
        checks["vector_store"] = False
        all_ready = False

    # Check Queue
    try:
        queue = get_queue_client()
        # Just verify connection
        checks["queue"] = True
    except Exception as e:
        logger.warning("readiness_check_queue_failed", error=str(e))
        checks["queue"] = False
        all_ready = False

    return ReadinessResponse(
        ready=all_ready,
        checks=checks,
    )


@router.get(
    "/health/details",
    response_model=HealthCheckResponse,
    summary="Detailed health check",
    description="Detailed health status of all components",
)
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """Detailed health check with component status."""
    checks: Dict[str, Dict[str, Any]] = {}
    overall_status = "healthy"

    # Database
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = {"status": "healthy", "details": "Connected"}
    except Exception as e:
        checks["database"] = {"status": "unhealthy", "details": str(e)}
        overall_status = "degraded"

    # Storage
    try:
        s3_client = get_s3_client()
        await s3_client.head_bucket(Bucket=settings.s3_bucket_raw)
        checks["storage"] = {"status": "healthy", "details": f"Bucket: {settings.s3_bucket_raw}"}
    except Exception as e:
        checks["storage"] = {"status": "unhealthy", "details": str(e)}
        overall_status = "degraded"

    # Qdrant
    try:
        qdrant = get_qdrant_client()
        collections = await qdrant.get_collections()
        checks["vector_store"] = {
            "status": "healthy",
            "details": f"Collections: {len(collections.collections)}",
        }
    except Exception as e:
        checks["vector_store"] = {"status": "unhealthy", "details": str(e)}
        overall_status = "degraded"

    # Queue
    try:
        queue = get_queue_client()
        checks["queue"] = {"status": "healthy", "details": "Connected"}
    except Exception as e:
        checks["queue"] = {"status": "unhealthy", "details": str(e)}
        overall_status = "degraded"

    return HealthCheckResponse(
        status=overall_status,
        version=settings.app_version,
        timestamp=datetime.utcnow(),
        checks=checks,
    )