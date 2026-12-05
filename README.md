# Folio — Multimodal RAG with MinerU

A production-ready multimodal Retrieval-Augmented Generation (RAG) system that processes documents (PDFs, Word, images) using MinerU for structured extraction, generates captions for visual content using vision models, and provides streaming cited responses with an interactive Evidence Panel.

## Features

- **Document Ingestion**: Upload PDFs, Word documents, and images with drag-and-drop
- **Structured Extraction**: MinerU 4.x parses text, tables, figures, charts, and formulas
- **Vision Captions**: VLM-generated descriptions for figures, tables, and equations
- **Hybrid Search**: Dense vectors (BAAI/bge-m3) + BM25 sparse search via Qdrant
- **Streaming Chat**: SSE-based streaming responses with inline citations
- **Evidence Panel**: Interactive slide-over with modality-specific viewers:
  - Text: Markdown with syntax highlighting
  - Tables: Sortable, searchable, CSV export
  - Figures: Zoom, pan, download
  - Formulas: KaTeX rendering + LaTeX copy
- **Dual Deployment**: Local Docker Compose + AWS Terraform (ECS Fargate)
- **GPU Optional**: CPU-friendly MinerU flash tier, GPU tiers for higher accuracy

## Architecture

```
Browser (React) ──► ALB ─┬─► web  (nginx, static React)
                         └─► api  (FastAPI: upload, search, streaming chat)
                               │ upload            │ query
                               ▼                   ▼
                        S3 (raw/, parsed/)     Qdrant (vectors + payload)
                               │ enqueue
                               ▼
                        SQS ingest queue ──► worker (GPU, scales 0..N)
                                                 MinerU → chunk by modality → VLM captions
                                                 → embeddings → Qdrant;  status → Postgres
```

## Quick Start (Local)

```bash
# Prerequisites: Docker Desktop, 16GB+ RAM
git clone <repository-url>
cd Multi_Modal_RAG_MinerU

# Configure environment
cp .env.example .env
# Edit .env with your LLM API key (GROQ_API_KEY, ANTHROPIC_API_KEY, or OPENAI_API_KEY)

# Start development stack (CPU mode)
./scripts/deploy-local.sh start

# Or with GPU support (requires NVIDIA Container Toolkit)
./scripts/deploy-local.sh start --gpu
```

**Access Points:**
- Web UI: http://localhost:8080
- API Docs: http://localhost:8000/docs
- MinIO Console: http://localhost:9001 (minioadmin/minioadmin)
- Qdrant Dashboard: http://localhost:6333/dashboard

## AWS Production Deployment

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your values (certificate_arn, allowed_cidrs, db_password, LLM keys)

terraform init
terraform apply

# Build and push images
cd ../..
./scripts/push-ecr.sh prod v1.0.0

# Update services with new images
cd infra/terraform
terraform apply -var="api_image_tag=v1.0.0" -var="web_image_tag=v1.0.0" -var="worker_image_tag=v1.0.0"
```

## Configuration

### Required Environment Variables

```bash
# LLM Provider (choose one)
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_key_here

# Or for local LLM (Ollama/vLLM)
LLM_PROVIDER=local
OPENAI_BASE_URL=http://host.docker.internal:11434/v1
LLM_MODEL=llama3.1:70b

# Embeddings (local by default)
EMBED_MODEL=BAAI/bge-m3
EMBED_PROVIDER=local

# MinerU tier (flash=cpu, basic/standard/advanced=gpu)
MINERU_TIER=flash
```

See [deployment-local.md](docs/deployment-local.md) and [deployment-aws.md](docs/deployment-aws.md) for full configuration.

## Project Structure

```
Multi_Modal_RAG_MinerU/
├── backend/           # FastAPI application
│   ├── app/
│   │   ├── api/       # Routes, schemas, middleware
│   │   ├── db/        # SQLAlchemy models, repositories
│   │   ├── embeddings/ # Embedding providers
│   │   ├── ingest/    # Pipeline, status tracking
│   │   ├── jobs/      # SQS queue abstraction
│   │   ├── llm/       # LLM provider abstraction
│   │   ├── parsing/   # MinerU, chunking, VLM
│   │   ├── rag/       # Retrieve, answer, citations
│   │   ├── storage/   # S3/MinIO client
│   │   ├── vectorstore/ # Qdrant client, schema
│   │   ├── worker/    # Worker entry, handler, heartbeat
│   │   └── utils/     # Logging, metrics, validation
│   └── tests/
├── frontend/          # React + TypeScript + Vite
│   ├── src/
│   │   ├── api/       # Client, types
│   │   ├── components/ # Library, Chat, Evidence, common
│   │   ├── hooks/     # useChat, useDocuments, useSSE
│   │   ├── pages/     # Library, Chat, Settings
│   │   └── stores/    # Zustand stores
│   └── public/
├── infra/
│   ├── docker/        # Dockerfiles, compose.yml
│   └── terraform/     # AWS infrastructure modules
├── scripts/           # Deployment helpers
└── docs/              # Documentation
```

## Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, TypeScript, Vite, TanStack Query, Zustand, Tailwind CSS |
| API | FastAPI, SQLAlchemy 2.0, Pydantic, Uvicorn |
| Worker | Python asyncio, MinerU, sentence-transformers |
| Vector DB | Qdrant (hybrid dense + sparse search) |
| Database | PostgreSQL 15 |
| Queue | SQS / ElasticMQ |
| Storage | S3 / MinIO |
| Orchestration | ECS Fargate, Terraform |
| CI/CD | GitHub Actions |

## Development

```bash
# Backend
cd backend
poetry install
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Frontend
cd frontend
npm install
npm run dev

# Run tests
cd backend && poetry run pytest -v --cov=app
cd frontend && npm test
```

## Documentation

- [Architecture](docs/architecture.md) — System design and data flows
- [API Reference](docs/api.md) — OpenAPI endpoints
- [Local Deployment](docs/deployment-local.md) — Docker Compose guide
- [AWS Deployment](docs/deployment-aws.md) — Terraform production guide
- [Tuning Guide](docs/tuning.md) — Performance optimization

## License

MIT License — see [LICENSE](LICENSE) for details.