# Local Deployment Guide

## Prerequisites

- Docker Desktop 4.0+ (with Kubernetes disabled)
- Docker Compose 2.0+
- 16GB+ RAM recommended
- NVIDIA GPU + Docker GPU support (optional, for advanced MinerU tiers)
- Git
- API keys for LLM providers (Groq, OpenAI, Anthropic, etc.)

## Quick Start

```bash
# Clone repository
git clone <repository-url>
cd Multi_Modal_RAG_MinerU

# Copy environment template
cp .env.example .env

# Edit .env with your API keys
# At minimum, set one LLM provider key:
# GROQ_API_KEY=gsk_...
# or
# ANTHROPIC_API_KEY=sk-ant-...
# or
# OPENAI_API_KEY=sk-...

# Start development stack (CPU mode)
./scripts/deploy-local.sh start

# Or with GPU support (requires NVIDIA Container Toolkit)
./scripts/deploy-local.sh start --gpu
```

## Access Points

| Service | URL | Credentials |
|---------|-----|-------------|
| Web UI | http://localhost:8080 | - |
| API Docs | http://localhost:8000/docs | - |
| API Health | http://localhost:8000/health | - |
| MinIO Console | http://localhost:9001 | minioadmin / minioadmin |
| Qdrant Dashboard | http://localhost:6333/dashboard | - |
| ElasticMQ | http://localhost:9324 | - |

## Environment Configuration

### Required Variables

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
```

### Optional Variables

```bash
# MinerU tier (flash=cpu, basic/standard/advanced=gpu)
MINERU_TIER=flash

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/mmrag

# Vector Store
QDRANT_URL=http://qdrant:6333

# Object Storage
S3_ENDPOINT=http://minio:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_BUCKET_RAW=mmrag-raw
S3_BUCKET_PARSED=mmrag-parsed

# Queue
SQS_ENDPOINT=http://elasticmq:9324
SQS_QUEUE_URL=http://elasticmq:9324/000000000000/ingest
SQS_DLQ_URL=http://elasticmq:9324/000000000000/ingest-dlq

# Logging
LOG_LEVEL=INFO
```

## GPU Support

### Requirements

- NVIDIA GPU with 8GB+ VRAM (16GB+ recommended for advanced tier)
- NVIDIA Container Toolkit installed
- Docker configured with nvidia runtime

### Enable GPU

```bash
# Verify GPU access
docker run --rm --gpus all nvidia/cuda:12.2-base nvidia-smi

# Start with GPU
./scripts/deploy-local.sh start --gpu

# Or set environment variable
export USE_GPU=true
./scripts/deploy-local.sh start
```

### MinerU Tiers

| Tier | GPU Required | VRAM | Speed | Quality |
|------|-------------|------|-------|---------|
| flash | No | - | Fast | Good |
| basic | Yes | 4GB | Medium | Better |
| standard | Yes | 8GB | Slow | Best |
| advanced | Yes | 16GB | Slowest | Best |

Set in `.env`:
```bash
MINERU_TIER=flash  # CPU mode (default)
MINERU_TIER=standard  # GPU mode
```

## Model Caching

MinerU models are cached in the `models/` directory (mapped to `/models` in containers).

```bash
# Pre-download models (optional, done automatically on first run)
./scripts/download-models.sh

# Models will be stored in ./models/
# Persists across container restarts
```

## Service Management

```bash
# Start services
./scripts/deploy-local.sh start [--gpu]

# Stop services
./scripts/deploy-local.sh stop

# Restart services
./scripts/deploy-local.sh restart [--gpu]

# View logs (all services)
./scripts/deploy-local.sh logs

# View logs for specific service
./scripts/deploy-local.sh logs api
./scripts/deploy-local.sh logs worker
./scripts/deploy-local.sh logs web

# Check status
./scripts/deploy-local.sh status

# Health check
./scripts/deploy-local.sh health
```

## Database Operations

```bash
# Run migrations
./scripts/init-db.sh local

# Access database directly
docker exec -it mmrag-postgres psql -U postgres -d mmrag

# Backup database
docker exec mmrag-postgres pg_dump -U postgres mmrag > backup.sql

# Restore database
cat backup.sql | docker exec -i mmrag-postgres psql -U postgres -d mmrag
```

## Development Workflow

### Backend Development

```bash
cd backend
poetry install
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development

```bash
cd frontend
npm install
npm run dev
# Access at http://localhost:3000 (proxies to API at localhost:8000)
```

### Running Tests

```bash
# Backend tests
cd backend
poetry run pytest -v --cov=app

# Frontend tests
cd frontend
npm test
npm run test:e2e
```

## Troubleshooting

### Services Won't Start

```bash
# Check Docker resources
docker system df
docker system prune -f

# Check port conflicts
lsof -i :8000 :8080 :6333 :9000 :9324 :5432

# Reset everything
./scripts/deploy-local.sh stop
docker compose -f infra/docker/compose.yml down -v
./scripts/deploy-local.sh start
```

### Worker Not Processing

```bash
# Check worker logs
./scripts/deploy-local.sh logs worker

# Check queue
curl http://localhost:9324/000000000000/ingest

# Check database for job status
docker exec -it mmrag-postgres psql -U postgres -d mmrag -c "SELECT * FROM ingest_jobs ORDER BY created_at DESC LIMIT 10;"
```

### GPU Not Detected

```bash
# Verify nvidia-container-toolkit
docker run --rm --gpus all nvidia/cuda:12.2-base nvidia-smi

# Check Docker daemon config
cat /etc/docker/daemon.json
# Should contain: {"runtimes": {"nvidia": {"path": "nvidia-container-runtime", "runtimeArgs": []}}}

# Restart Docker after installing toolkit
sudo systemctl restart docker
```

### Out of Memory

```bash
# Reduce worker concurrency
# In .env:
WORKER_CONCURRENCY=1

# Use flash tier
MINERU_TIER=flash

# Limit container memory in compose.yml
# deploy:
#   resources:
#     limits:
#       memory: 8G
```

### MinIO Access Issues

```bash
# Check MinIO logs
./scripts/deploy-local.sh logs minio

# Verify credentials in .env match compose.yml
# Default: minioadmin / minioadmin
```

## Data Persistence

Data is stored in Docker volumes:

```bash
# List volumes
docker volume ls | grep mmrag

# Backup volumes
docker run --rm -v mmrag_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_backup.tar.gz -C /data .
docker run --rm -v mmrag_qdrant_data:/data -v $(pwd):/backup alpine tar czf /backup/qdrant_backup.tar.gz -C /data .
docker run --rm -v mmrag_minio_data:/data -v $(pwd):/backup alpine tar czf /backup/minio_backup.tar.gz -C /data .

# Restore volumes
docker run --rm -v mmrag_postgres_data:/data -v $(pwd):/backup alpine tar xzf /backup/postgres_backup.tar.gz -C /data
```

## Updating

```bash
# Pull latest images
docker compose -f infra/docker/compose.yml pull

# Rebuild and restart
./scripts/deploy-local.sh restart
```

## Cleanup

```bash
# Stop and remove containers, networks
./scripts/deploy-local.sh stop

# Remove volumes (DELETES ALL DATA)
docker compose -f infra/docker/compose.yml down -v

# Remove images
docker rmi $(docker images -q mmrag*)
```