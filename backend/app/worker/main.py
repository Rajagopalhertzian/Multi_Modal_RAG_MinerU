"""
Worker main entry point for document processing.
"""
import asyncio
import uuid
import signal
import sys
from typing import Optional

from app.config import get_settings
from app.ingest.pipeline import run_worker
import structlog

logger = structlog.get_logger(__name__)
settings = get_settings()


# Global worker ID
worker_id = str(uuid.uuid4())[:8]
shutdown_event = asyncio.Event()


def setup_signal_handlers():
    """Setup signal handlers for graceful shutdown."""
    def signal_handler(signum, frame):
        logger.info("shutdown_signal_received", signal=signum)
        shutdown_event.set()

    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    # Windows doesn't have SIGTERM
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, signal_handler)


async def main():
    """Main worker entry point."""
    global worker_id

    logger.info("worker_starting", worker_id=worker_id, pid=sys.pid)

    setup_signal_handlers()

    # Ensure collection exists
    from app.vectorstore.qdrant import init_collection
    await init_collection()

    # Run worker loop
    try:
        await run_worker(worker_id)
    except asyncio.CancelledError:
        logger.info("worker_cancelled")
    except Exception as e:
        logger.exception("worker_fatal_error", error=str(e))
        sys.exit(1)
    finally:
        logger.info("worker_stopped", worker_id=worker_id)


if __name__ == "__main__":
    asyncio.run(main())