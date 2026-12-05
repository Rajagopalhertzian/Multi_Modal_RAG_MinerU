"""
Queue abstraction for SQS/ElasticMQ with async support.
"""
import json
import uuid
from typing import AsyncGenerator, Optional, List, Dict, Any
from contextlib import asynccontextmanager
from dataclasses import dataclass, asdict
from datetime import datetime
import aioboto3
from botocore.config import Config

from app.config import get_settings
from app.db.session import get_db_context
from app.db.repositories import IngestJobRepository
from app.db.models import IngestJobStatus

settings = get_settings()


# Session cache
_queue_session = None


def get_queue_session():
    """Get or create aioboto3 session for queue."""
    global _queue_session
    if _queue_session is None:
        _queue_session = aioboto3.Session()
    return _queue_session


@asynccontextmanager
async def get_queue_client() -> AsyncGenerator:
    """Get async SQS client."""
    session = get_queue_session()
    config = Config(
        retries={"max_attempts": 3, "mode": "adaptive"},
        connect_timeout=10,
        read_timeout=30,
    )

    async with session.client(
        "sqs",
        endpoint_url=settings.sqs_endpoint,
        aws_access_key_id=settings.s3_access_key,  # Same creds for ElasticMQ
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.aws_region,
        config=config,
    ) as client:
        yield client


@dataclass
class IngestMessage:
    """Message for document ingestion."""
    document_id: str
    s3_key_raw: str
    s3_bucket_raw: str
    filename: str
    content_type: str
    message_id: str = None

    def __post_init__(self):
        if self.message_id is None:
            self.message_id = str(uuid.uuid4())

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, json_str: str) -> "IngestMessage":
        data = json.loads(json_str)
        return cls(**data)


async def enqueue_ingest_job(
    db_session=None,
    document_id: uuid.UUID = None,
    s3_key_raw: str = None,
    filename: str = None,
    content_type: str = None,
) -> str:
    """Enqueue an ingest job to SQS."""
    # If db_session not provided, create one
    if db_session is None:
        async with get_db_context() as db:
            return await _enqueue_ingest_job_internal(db, document_id, s3_key_raw, filename, content_type)
    return await _enqueue_ingest_job_internal(db_session, document_id, s3_key_raw, filename, content_type)


async def _enqueue_ingest_job_internal(
    db,
    document_id: uuid.UUID,
    s3_key_raw: str,
    filename: str,
    content_type: str,
) -> str:
    """Internal function to enqueue ingest job."""
    job_repo = IngestJobRepository(db)
    queue = await get_queue_client().__aenter__()

    # Create message
    message = IngestMessage(
        document_id=str(document_id),
        s3_key_raw=s3_key_raw,
        s3_bucket_raw=settings.s3_bucket_raw,
        filename=filename,
        content_type=content_type,
    )

    # Send to SQS
    response = await queue.send_message(
        QueueUrl=settings.sqs_queue_url,
        MessageBody=message.to_json(),
        MessageAttributes={
            "document_id": {"StringValue": str(document_id), "DataType": "String"},
            "message_type": {"StringValue": "ingest", "DataType": "String"},
        },
    )

    sqs_message_id = response["MessageId"]

    # Create ingest job record
    job = await job_repo.create(
        IngestJob(
            document_id=document_id,
            status=IngestJobStatus.PENDING,
            sqs_message_id=sqs_message_id,
        )
    )

    return sqs_message_id


async def receive_messages(
    max_messages: int = 10,
    wait_time: int = 20,
) -> List[Dict[str, Any]]:
    """Receive messages from SQS queue."""
    queue = await get_queue_client().__aenter__()

    response = await queue.receive_message(
        QueueUrl=settings.sqs_queue_url,
        MaxNumberOfMessages=max_messages,
        WaitTimeSeconds=wait_time,
        VisibilityTimeout=settings.sqs_visibility_timeout,
        MessageAttributeNames=["All"],
    )

    messages = response.get("Messages", [])
    return messages


async def delete_message(receipt_handle: str) -> None:
    """Delete a message from SQS queue."""
    queue = await get_queue_client().__aenter__()

    await queue.delete_message(
        QueueUrl=settings.sqs_queue_url,
        ReceiptHandle=receipt_handle,
    )


async def change_visibility(receipt_handle: str, visibility_timeout: int) -> None:
    """Change message visibility timeout (heartbeat)."""
    queue = await get_queue_client().__aenter__()

    await queue.change_message_visibility(
        QueueUrl=settings.sqs_queue_url,
        ReceiptHandle=receipt_handle,
        VisibilityTimeout=visibility_timeout,
    )


async def send_to_dlq(message_body: str, error: str) -> None:
    """Send message to dead letter queue."""
    queue = await get_queue_client().__aenter__()

    await queue.send_message(
        QueueUrl=settings.sqs_dlq_url,
        MessageBody=message_body,
        MessageAttributes={
            "error": {"StringValue": error, "DataType": "String"},
            "original_queue": {"StringValue": settings.sqs_queue_url, "DataType": "String"},
        },
    )


class WorkerHeartbeat:
    """Heartbeat manager for long-running worker tasks."""

    def __init__(self, receipt_handle: str, interval: int = 30):
        self.receipt_handle = receipt_handle
        self.interval = interval
        self._running = False
        self._task = None

    async def start(self):
        """Start heartbeat."""
        self._running = True
        import asyncio
        self._task = asyncio.create_task(self._heartbeat_loop())

    async def stop(self):
        """Stop heartbeat."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _heartbeat_loop(self):
        """Periodically extend visibility timeout."""
        import asyncio
        while self._running:
            try:
                await change_visibility(self.receipt_handle, self.interval * 2)
                await asyncio.sleep(self.interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                # Log but continue
                import structlog
                logger = structlog.get_logger(__name__)
                logger.warning("heartbeat_failed", error=str(e))
                await asyncio.sleep(self.interval)