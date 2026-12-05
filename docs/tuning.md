# Performance Tuning Guide

This guide covers performance optimization for the Folio multimodal RAG system across all components.

## Quick Reference

| Component | Key Parameters | Typical Values |
|-----------|---------------|----------------|
| MinerU | `MINERU_TIER`, batch size | flash (CPU), standard (8GB GPU) |
| Embeddings | `EMBED_MODEL`, batch size | BAAI/bge-m3, batch=32 |
| Qdrant | HNSW params, quantization | m=16, ef_construct=100, scalar quant |
| Worker | Concurrency, prefetch | 1-4 per GPU, prefetch=2 |
| API | Workers, pool sizes | 4 workers, db pool=20 |
| Database | Connection pool, indexes | pool=20, proper indexes |

---

## MinerU Configuration

### Tier Selection

| Tier | GPU Required | VRAM | Speed | Quality | Use Case |
|------|-------------|------|-------|---------|----------|
| flash | No | - | Fast | Good | CPU-only, dev, high throughput |
| basic | Yes | 4GB | Medium | Better | Light GPU, tables/figures |
| standard | Yes | 8GB | Slow | Best | Production GPU, complex docs |
| advanced | Yes | 16GB | Slowest | Best | Maximum accuracy, scientific |

```bash
# .env
MINERU_TIER=flash        # CPU mode (default)
MINERU_TIER=standard     # GPU mode for production
```

### Model Caching

Models are cached in `MINERU_HOME` (default: `/models` in container).

```bash
# Pre-download to avoid cold-start latency
./scripts/download-models.sh

# Verify cache
docker exec mmrag-worker ls -la /models
```

### Batch Processing

For multi-page documents, MinerU processes pages in batches. Configure via environment:

```bash
# Worker configuration
MINERU_BATCH_SIZE=4      # Pages per batch (GPU memory dependent)
MINERU_NUM_WORKERS=2     # Internal worker threads
```

### PDF Parser Options

```python
# In parsing/mineru.py - parser.parse() options
parse_options = {
    "formula_enable": True,      # Extract formulas
    "table_enable": True,        # Extract tables
    "figure_enable": True,       # Extract figures
    "ocr_enable": True,          # OCR for scanned PDFs
    "lang": "en",                # Language hint
}
```

---

## Embedding Optimization

### Model Selection

| Model | Dimensions | Dense | Sparse | ColBERT | Speed | Quality |
|-------|------------|-------|--------|---------|-------|---------|
| BAAI/bge-m3 | 1024 | ✓ | ✓ | ✓ | Medium | Excellent |
| BAAI/bge-large-en-v1.5 | 1024 | ✓ | ✗ | ✗ | Fast | Very Good |
| sentence-transformers/all-mpnet-base-v2 | 768 | ✓ | ✗ | ✗ | Fast | Good |
| Cohere embed-english-v3.0 | 1024 | ✓ | ✗ | ✗ | API | Excellent |
| OpenAI text-embedding-3-large | 3072 | ✓ | ✗ | ✗ | API | Excellent |

```bash
# .env
EMBED_MODEL=BAAI/bge-m3           # Default: best for hybrid search
EMBED_PROVIDER=local              # local, bedrock, cohere, openai
EMBED_BATCH_SIZE=32               # Batch size for encoding
EMBED_MAX_LENGTH=512              # Max token length
```

### Local Embedding Performance

```bash
# Use GPU for embeddings (if available)
EMBED_DEVICE=cuda                 # cuda, cpu, mps

# Quantization for faster inference
EMBED_QUANTIZE=int8               # none, int8, int4

# ONNX runtime optimization
EMBED_USE_ONNX=true               # Use ONNX Runtime
```

### Batch Embedding Tuning

```python
# In embeddings/provider.py
batch_config = {
    "batch_size": 32,
    "show_progress_bar": False,
    "convert_to_numpy": True,
    "normalize_embeddings": True,
}
```

---

## Qdrant Vector Store Tuning

### Collection Configuration

```python
# In vectorstore/qdrant.py
collection_config = {
    "vectors": {
        "size": 1024,
        "distance": "Cosine",
        "hnsw_config": {
            "m": 16,                    # Connections per node (8-64)
            "ef_construct": 100,        # Build-time accuracy (50-400)
            "full_scan_threshold": 10000,  # Fallback to brute force
            "on_disk": False,           # Keep HNSW in memory
            "payload_m": 16,            # Payload index HNSW
        },
        "quantization_config": {
            "scalar": {
                "type": "int8",
                "quantile": 0.99,
                "always_ram": True,
            }
        }
    },
    "sparse_vectors": {
        "bm25": {}  # BM25 sparse vector config
    },
    "optimizers_config": {
        "deleted_threshold": 0.2,
        "vacuum_min_vector_number": 1000,
        "default_segment_number": 2,
        "max_segment_size": 200000,
        "memmap_threshold": 50000,
        "indexing_threshold": 20000,
        "flush_interval_sec": 5,
        "max_optimization_threads": 2,
    }
}
```

### HNSW Parameter Guidelines

| Dataset Size | m | ef_construct | ef_search |
|-------------|---|--------------|-----------|
| < 10K | 16 | 100 | 64 |
| 10K - 100K | 24 | 200 | 128 |
| 100K - 1M | 32 | 400 | 256 |
| > 1M | 48 | 500 | 512 |

### Search Parameters

```python
# In rag/retrieve.py
search_params = {
    "hnsw_ef": 128,              # Search-time accuracy (higher = slower, more accurate)
    "exact": False,              # Use HNSW (False) or exact (True)
    "quantization": "auto",      # Use quantization if available
}

# Hybrid search weights
hybrid_config = {
    "dense_weight": 0.7,
    "sparse_weight": 0.3,
    "fusion": "rrf",             # rrf (Reciprocal Rank Fusion) or dbsf
    "rrf_k": 60,
}
```

### Quantization

Enable scalar quantization for memory savings (2-4x smaller):

```python
# In vectorstore/qdrant.py - during collection creation
quantization_config = models.ScalarQuantization(
    scalar=models.ScalarQuantizationConfig(
        type=models.ScalarType.INT8,
        quantile=0.99,
        always_ram=True
    )
)
```

**Trade-off:** ~2-5% recall drop for 4x memory reduction.

### Sharding & Replication (Production)

```hcl
# Terraform - qdrant module
qdrant_replicas = 2              # HA replicas
qdrant_shards = 4                # Shards for horizontal scaling
```

---

## Worker Scaling

### Concurrency Configuration

```bash
# .env
WORKER_CONCURRENCY=2             # Parallel jobs per worker (1-4)
WORKER_PREFETCH_COUNT=4          # SQS prefetch multiplier
WORKER_VISIBILITY_TIMEOUT=1800   # 30 min for long MinerU jobs
```

### GPU Worker Sizing

| GPU | VRAM | Max Concurrency | Recommended Tier |
|-----|------|-----------------|------------------|
| T4 | 16GB | 2 | standard |
| A10G | 24GB | 3 | standard/advanced |
| A100 | 40/80GB | 4-8 | advanced |

### Autoscaling Policy (AWS)

```hcl
# Terraform - autoscaling module
worker_scaling_policy = {
  scale_up_threshold = 10      # Messages per worker
  scale_down_threshold = 2     # Messages per worker
  min_capacity = 0
  max_capacity = 10
  cooldown = 300               # 5 minutes
}
```

### Visibility Heartbeat

Long-running MinerU jobs need heartbeat to prevent SQS message timeout:

```python
# In worker/heartbeat.py
HEARTBEAT_INTERVAL = 30        # Seconds
VISIBILITY_EXTENSION = 300     # Extend by 5 minutes each heartbeat
MAX_VISIBILITY = 3600          # Max 1 hour total
```

---

## API Performance

### Uvicorn Workers

```bash
# Production
API_WORKERS=4                   # CPU cores
API_WORKER_CLASS=uvicorn.workers.UvicornWorker
API_MAX_REQUESTS=1000           # Restart worker after N requests
API_MAX_REQUESTS_JITTER=100     # Randomize to avoid thundering herd
```

### Connection Pooling

```python
# In db/session.py
engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,               # Core connections
    max_overflow=10,            # Additional burst connections
    pool_timeout=30,            # Wait for connection
    pool_recycle=3600,          # Recycle connections hourly
    pool_pre_ping=True,         # Validate connections
)

# Qdrant client pool
QDRANT_POOL_SIZE=10
QDRANT_TIMEOUT=30.0

# S3 client pool
S3_MAX_POOL_CONNECTIONS=50
```

### Caching

```python
# Redis cache for frequent queries (optional)
REDIS_URL=redis://redis:6379
CACHE_TTL_SEARCH=300           # 5 minutes
CACHE_TTL_EMBEDDINGS=86400     # 24 hours for embeddings
```

### Response Compression

```python
# In main.py
app.add_middleware(GZipMiddleware, minimum_size=1000)
```

---

## Database Optimization

### Indexes

```sql
-- Essential indexes (created via migrations)
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_created_at ON documents(created_at DESC);
CREATE INDEX idx_chunks_document_id ON document_chunks(document_id);
CREATE INDEX idx_chunks_modality ON document_chunks(modality);
CREATE INDEX idx_ingest_jobs_status ON ingest_jobs(status);
CREATE INDEX idx_ingest_jobs_document_id ON ingest_jobs(document_id);

-- For hybrid search filtering
CREATE INDEX idx_chunks_doc_modality ON document_chunks(document_id, modality);
```

### Query Optimization

```python
# Use selectinload for relationships
query = select(Document).options(
    selectinload(Document.chunks).selectinload(DocumentChunk.embeddings)
)

# Pagination with keyset (better than offset)
WHERE id > :last_seen_id ORDER BY id LIMIT :page_size
```

### Connection Pool (Production)

```bash
# RDS Proxy for connection pooling (recommended for Lambda/ECS)
RDS_PROXY_ENDPOINT=proxy-xxx.proxy-xxx.us-east-1.rds.amazonaws.com
DATABASE_URL=postgresql+asyncpg://user:pass@${RDS_PROXY_ENDPOINT}/mmrag
```

---

## Frontend Performance

### Build Optimization

```bash
# Production build
npm run build

# Analyze bundle
npm run build -- --mode analyze
```

### Code Splitting

```tsx
// Lazy load heavy components
const EvidencePanel = lazy(() => import('./components/Evidence/EvidencePanel'));
const TableViewer = lazy(() => import('./components/Evidence/TableViewer'));
```

### TanStack Query Caching

```typescript
// In hooks/useDocuments.ts
queryClient.setQueryDefaults(['documents'], {
  staleTime: 30_000,      // 30 seconds
  cacheTime: 5 * 60_000,  // 5 minutes
  refetchOnWindowFocus: false,
});
```

### Virtualization for Large Lists

```tsx
// In DocumentList.tsx for 100+ documents
import { useVirtualizer } from '@tanstack/react-virtual';

const virtualizer = useVirtualizer({
  count: documents.length,
  getScrollElement: () => parentRef.current,
  estimateSize: () => 120,
  overscan: 5,
});
```

---

## Monitoring & Profiling

### Prometheus Metrics

Key metrics exposed at `/metrics`:

```
# API
http_requests_total{method,endpoint,status}
http_request_duration_seconds{method,endpoint}
active_connections

# Worker
worker_jobs_processed_total{status}
worker_job_duration_seconds{stage}
worker_queue_depth

# Database
db_pool_connections_active
db_pool_connections_idle
db_query_duration_seconds{query_type}

# Qdrant
qdrant_search_duration_seconds
qdrant_points_total
qdrant_memory_usage_bytes

# MinerU
mineru_parse_duration_seconds{tier}
mineru_pages_processed_total
```

### Grafana Dashboards

Import dashboards for:
- API latency and error rates
- Worker throughput and queue depth
- Qdrant search performance
- Database connection pool
- GPU utilization (worker)

### Profiling

```bash
# Python profiling
cd backend
poetry run py-spy record -o profile.svg --pid $(pgrep -f uvicorn)

# Or use cProfile
python -m cProfile -o profile.stats -m uvicorn app.main:app

# Frontend profiling
cd frontend
npm run dev -- --profile
```

---

## Benchmarking

### Ingest Pipeline Benchmark

```bash
# Test with sample documents
cd backend
poetry run python -m benchmarks.ingest_benchmark \
  --documents ./test_docs \
  --tier standard \
  --concurrency 2
```

### Search Benchmark

```bash
# Benchmark search latency
poetry run python -m benchmarks.search_benchmark \
  --queries ./test_queries.json \
  --iterations 100 \
  --concurrency 10
```

### Chat Benchmark

```bash
# Load test chat endpoint
locust -f benchmarks/chat_locust.py \
  --host http://localhost:8000 \
  --users 50 \
  --spawn-rate 5 \
  --run-time 60s
```

---

## Common Bottlenecks & Solutions

| Symptom | Cause | Solution |
|---------|-------|----------|
| High API latency | Cold Qdrant | Warm up collections, increase replicas |
| Worker OOM | Large PDFs + GPU tier | Reduce concurrency, use flash tier |
| Slow search | Large collection | Add quantization, increase ef_search |
| DB connection exhaustion | Too many API workers | Reduce workers, add RDS Proxy |
| High embed latency | CPU embeddings | Use GPU, batch embeddings, ONNX |
| SSE timeouts | Long LLM generation | Increase proxy timeouts, stream earlier |
| MinIO slow uploads | Network | Use presigned URLs, multipart upload |

---

## Capacity Planning

### Estimating Resources

| Documents | Pages/Doc | Chunks/Page | Total Chunks | Qdrant RAM (HNSW) | GPU Workers |
|-----------|-----------|-------------|--------------|-------------------|-------------|
| 1,000 | 10 | 3 | 30,000 | ~2 GB | 1 |
| 10,000 | 10 | 3 | 300,000 | ~12 GB | 2-3 |
| 100,000 | 10 | 3 | 3,000,000 | ~80 GB | 5-10 |
| 1,000,000 | 10 | 3 | 30,000,000 | ~600 GB | 20+ |

### Cost Optimization

1. **Use flash tier** for CPU-only workloads (70% cost reduction)
2. **Fargate Spot** for worker tasks (up to 70% savings)
3. **Quantization** for Qdrant (4x memory reduction)
4. **S3 Intelligent Tiering** for document storage
5. **RDS Instance Scheduling** for non-production

---

## Troubleshooting Performance

### High Latency Checklist

- [ ] Check Qdrant `ef_search` parameter
- [ ] Verify quantization is enabled
- [ ] Check worker queue depth
- [ ] Monitor GPU memory usage
- [ ] Check database connection pool saturation
- [ ] Verify network latency between services

### Low Throughput Checklist

- [ ] Increase worker concurrency
- [ ] Check SQS prefetch count
- [ ] Verify MinerU tier matches hardware
- [ ] Check embedding batch size
- [ ] Monitor CPU utilization on API workers

### Memory Issues Checklist

- [ ] Enable Qdrant quantization
- [ ] Reduce worker concurrency
- [ ] Use flash tier instead of standard
- [ ] Limit chunk size in chunking config
- [ ] Check for memory leaks in worker

---

## Configuration Summary

### Production .env Template

```bash
# MinerU
MINERU_TIER=standard
MINERU_BATCH_SIZE=4
MINERU_HOME=/models

# Embeddings
EMBED_MODEL=BAAI/bge-m3
EMBED_PROVIDER=local
EMBED_DEVICE=cuda
EMBED_BATCH_SIZE=32
EMBED_QUANTIZE=int8
EMBED_USE_ONNX=true

# Qdrant
QDRANT_HNSW_M=32
QDRANT_HNSW_EF_CONSTRUCT=400
QDRANT_HNSW_EF_SEARCH=256
QDRANT_QUANTIZATION=int8

# Worker
WORKER_CONCURRENCY=2
WORKER_PREFETCH_COUNT=4
WORKER_VISIBILITY_TIMEOUT=1800

# API
API_WORKERS=4
API_MAX_REQUESTS=1000

# Database
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_RECYCLE=3600

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
```