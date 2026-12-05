# Folio Architecture Documentation

## Overview

Folio is a production-ready multimodal RAG (Retrieval-Augmented Generation) system that processes documents (PDFs, Word, images) using MinerU for structured extraction, generates captions for visual content using vision models, and provides streaming cited responses with an interactive Evidence Panel.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Browser (React)                                │
└──────────────────────────────────┬──────────────────────────────────────────┘
                                   │ HTTPS
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              ALB (HTTPS + WAF)                              │
└────────────────────────────┬───────────────────────────┬────────────────────┘
                             │                           │
              ┌──────────────▼──────────────┐  ┌─────────▼─────────┐
              │        Web (nginx)          │  │    API (FastAPI)  │
              │   React + Static Assets     │  │  Upload, Search,  │
              │                             │  │  Chat (SSE)       │
              └─────────────────────────────┘  └────────┬──────────┘
                                                        │
                    ┌───────────────────────────────────┼───────────────────┐
                    │                                   │                   │
                    ▼                                   ▼                   ▼
            ┌───────────────┐                 ┌───────────────┐     ┌───────────────┐
            │  S3 (MinIO)   │                 │  Qdrant       │     │  SQS          │
            │  raw/         │                 │  (Vectors +   │     │  (ElasticMQ)  │
            │  parsed/      │                 │   Payload)    │     │  Ingest Queue │
            └───────────────┘                 └───────────────┘     └───────┬───────┘
                                                                           │
                                                                           ▼
                                                                ┌─────────────────────┐
                                                                │  Worker (GPU)       │
                                                                │  Scales 0..N        │
                                                                │  MinerU → Chunk →   │
                                                                │  VLM → Embed →      │
                                                                │  Index              │
                                                                └──────────┬──────────┘
                                                                           │
                                                                           ▼
                                                                ┌─────────────────────┐
                                                                │  Postgres           │
                                                                │  (Documents, Jobs,  │
                                                                │   Collections)      │
                                                                └─────────────────────┘
```

## Components

### 1. Frontend (React + TypeScript + Vite)

- **Library Page**: Document upload (drag-drop, multipart), list with status, delete
- **Chat Page**: Streaming chat interface with SSE, citation inline rendering
- **Evidence Panel**: Slide-over panel with modality-specific viewers:
  - Text: Markdown rendering with syntax highlighting
  - Table: Sortable, searchable, CSV export
  - Figure: Zoom, pan, download
  - Formula: KaTeX rendering + LaTeX copy

### 2. API (FastAPI)

- **POST /api/v1/upload**: Presigned URL upload, returns document_id
- **GET /api/v1/documents**: Paginated document list with status
- **DELETE /api/v1/documents/{id}**: Delete document + vectors
- **POST /api/v1/search**: Hybrid search (dense + BM25)
- **POST /api/v1/chat**: SSE streaming chat with citations
- **GET /health**: Liveness/readiness/dependency checks

### 3. Worker (Async, GPU-optional)

- Consumes from SQS/ElasticMQ
- Visibility heartbeat for long-running tasks
- Pipeline: Download → MinerU Parse → Chunk → VLM Caption → Embed → Index
- Status updates to Postgres
- Scales 0..N based on queue depth

### 4. MinerU Parser (4.x)

- `parser.parse()` API for structured extraction
- Tiers: flash (CPU), basic, standard, advanced (GPU)
- Output: Text, Table, Figure, Chart, Equation blocks
- Model caching via MINERU_HOME volume

### 5. Vision Language Models

- Provider abstraction: Groq, AWS Bedrock, OpenAI, Anthropic, Local (Ollama/vLLM)
- Batch processing for efficiency
- Prompts optimized per modality (figure, table, formula)

### 6. Embeddings

- Provider abstraction: Local (sentence-transformers), Bedrock, Cohere, OpenAI
- Default: BAAI/bge-m3 (1024d dense + sparse + ColBERT)
- Collection per embedding model (dimension isolation)

### 7. Vector Store (Qdrant)

- Hybrid search: dense vector + BM25 (sparse)
- Payload filtering by document, modality, page
- HNSW index for fast ANN search
- EFS persistence for production

### 8. Database (PostgreSQL + SQLAlchemy 2.0)

- Models: Document, DocumentChunk, IngestJob, Collection
- Async throughout (asyncpg)
- Repository pattern for data access

## Data Flow

### Ingest Pipeline

```
1. User uploads file → Presigned S3 URL
2. API creates Document record (status: pending)
3. API enqueues IngestJob to SQS
4. Worker picks up job
5. Download from S3 → MinerU parse
6. Modality-aware chunking
7. VLM captions for figures/tables/formulas
8. Embeddings (dense + sparse)
9. Upsert to Qdrant with payload
10. Update Document status → completed
```

### Query Pipeline

```
1. User sends query + optional filters
2. Hybrid search (dense + BM25) in Qdrant
3. MMR diversification
4. Assemble context with citations
5. Stream LLM response with inline citations
6. Return Evidence Panel data on citation click
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| LLM_PROVIDER | groq, bedrock, openai, anthropic, local | groq |
| LLM_MODEL | Model name | llama-3.3-70b-versatile |
| EMBED_MODEL | Embedding model | BAAI/bge-m3 |
| EMBED_PROVIDER | local, bedrock, cohere, openai | local |
| MINERU_TIER | flash, basic, standard, advanced | flash |
| DATABASE_URL | Postgres connection | postgresql+asyncpg://... |
| QDRANT_URL | Qdrant connection | http://qdrant:6333 |
| SQS_QUEUE_URL | SQS/ElasticMQ URL | http://elasticmq:9324/... |
| S3_ENDPOINT | S3/MinIO endpoint | http://minio:9000 |

## Deployment

### Local Development

```bash
cp .env.example .env
# Edit .env with your API keys
./scripts/deploy-local.sh start [--gpu]
```

### AWS Production

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars
terraform init
terraform apply
./scripts/push-ecr.sh prod v1.0.0
```

## Security

- ALB with CIDR allowlist (configurable)
- HTTPS via ACM certificate
- WAF with AWS managed rules
- IAM least-privilege roles
- Secrets via AWS Secrets Manager
- No hardcoded credentials

## Observability

- Structured JSON logging (structlog)
- Prometheus metrics at /metrics
- CloudWatch logs for all services
- Health checks: liveness, readiness, dependencies
- X-Ray tracing (optional)

## Scaling

- API: CPU-based autoscaling (2-6 tasks)
- Web: CPU-based autoscaling (2-4 tasks)
- Worker: Queue-depth autoscaling (0-10 tasks)
- Qdrant: Manual replica scaling
- Database: Vertical scaling + read replicas

## Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, TypeScript, Vite, TanStack Query, Zustand, Tailwind |
| API | FastAPI, SQLAlchemy 2.0, Pydantic, Uvicorn |
| Worker | Python asyncio, MinerU, sentence-transformers |
| Vector DB | Qdrant (hybrid search) |
| Database | PostgreSQL 15 |
| Queue | SQS / ElasticMQ |
| Storage | S3 / MinIO |
| Orchestration | ECS Fargate, Terraform |
| CI/CD | GitHub Actions |