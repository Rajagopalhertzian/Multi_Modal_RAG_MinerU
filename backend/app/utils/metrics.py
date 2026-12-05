"""
Prometheus metrics for monitoring.
"""
from prometheus_client import Counter, Histogram, Gauge, Info
from app.config import get_settings

settings = get_settings()

# Application info
app_info = Info("mmrag_app", "Application information")
app_info.info({"version": settings.app_version})

# HTTP metrics
http_requests_total = Counter(
    "mmrag_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

http_request_duration = Histogram(
    "mmrag_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# Ingest metrics
ingest_jobs_total = Counter(
    "mmrag_ingest_jobs_total",
    "Total ingest jobs",
    ["status"],  # started, completed, failed
)

ingest_job_duration = Histogram(
    "mmrag_ingest_job_duration_seconds",
    "Ingest job duration in seconds",
    ["stage"],  # parsing, chunking, captioning, embedding, indexing
    buckets=[1, 5, 10, 30, 60, 120, 300, 600],
)

ingest_documents_total = Counter(
    "mmrag_ingest_documents_total",
    "Total documents ingested",
    ["modality"],  # text, table, figure, etc.
)

# Search metrics
search_requests_total = Counter(
    "mmrag_search_requests_total",
    "Total search requests",
    ["type"],  # hybrid, dense
)

search_duration = Histogram(
    "mmrag_search_duration_seconds",
    "Search duration in seconds",
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0],
)

search_results_count = Histogram(
    "mmrag_search_results_count",
    "Number of search results returned",
    buckets=[0, 1, 2, 5, 10, 20, 50],
)

# Chat metrics
chat_requests_total = Counter(
    "mmrag_chat_requests_total",
    "Total chat requests",
    ["type"],  # streaming, simple
)

chat_duration = Histogram(
    "mmrag_chat_duration_seconds",
    "Chat response duration in seconds",
    buckets=[0.5, 1, 2, 5, 10, 20, 30, 60],
)

chat_tokens_total = Counter(
    "mmrag_chat_tokens_total",
    "Total tokens used in chat",
    ["type"],  # prompt, completion
)

# LLM metrics
llm_requests_total = Counter(
    "mmrag_llm_requests_total",
    "Total LLM requests",
    ["provider", "model", "status"],  # success, error
)

llm_request_duration = Histogram(
    "mmrag_llm_request_duration_seconds",
    "LLM request duration in seconds",
    ["provider", "model"],
    buckets=[0.5, 1, 2, 5, 10, 20, 30, 60],
)

# Embedding metrics
embedding_requests_total = Counter(
    "mmrag_embedding_requests_total",
    "Total embedding requests",
    ["provider", "model", "status"],
)

embedding_duration = Histogram(
    "mmrag_embedding_duration_seconds",
    "Embedding generation duration in seconds",
    ["provider", "model"],
    buckets=[0.1, 0.5, 1, 2, 5, 10, 30],
)

# Vector store metrics
vector_store_requests_total = Counter(
    "mmrag_vector_store_requests_total",
    "Total vector store requests",
    ["operation", "status"],  # upsert, search, delete
)

vector_store_duration = Histogram(
    "mmrag_vector_store_duration_seconds",
    "Vector store operation duration in seconds",
    ["operation"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0],
)

# Storage metrics
storage_requests_total = Counter(
    "mmrag_storage_requests_total",
    "Total storage requests",
    ["operation", "status"],  # upload, download, delete
)

storage_bytes = Histogram(
    "mmrag_storage_bytes",
    "Storage operation bytes",
    ["operation"],
    buckets=[1024, 10240, 102400, 1048576, 10485760, 104857600],
)

# Queue metrics
queue_messages_total = Counter(
    "mmrag_queue_messages_total",
    "Total queue messages",
    ["operation", "status"],  # sent, received, deleted, dlq
)

queue_depth = Gauge(
    "mmrag_queue_depth",
    "Current queue depth",
)

# Database metrics
db_connections_active = Gauge(
    "mmrag_db_connections_active",
    "Active database connections",
)

db_query_duration = Histogram(
    "mmrag_db_query_duration_seconds",
    "Database query duration in seconds",
    ["operation"],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0],
)

# Worker metrics
worker_active = Gauge(
    "mmrag_worker_active",
    "Active worker count",
)

worker_jobs_processed = Counter(
    "mmrag_worker_jobs_processed_total",
    "Total jobs processed by worker",
    ["worker_id", "status"],
)