# Project-Level Rules

> Project-specific specialisation and corrections. Loaded after `org.md` and
> `team.md` as strict-additive guidance.
> Populated by practices-discovery and the self-learning loop.
>
> Use sparingly: most teams don't need a project layer. Reach for it
> only when this specific project needs stable, durable guidance beyond the
> team practice (for example, package-specific release checks or an additional
> regression suite for a legacy component).

## Way of Working

## Walking Skeleton

## Testing Posture

## Guard Policy

## Deployment

## Code Style

## Tech Stack

- **Frontend**: React 18, TypeScript, Vite, TanStack Query, Zustand, Tailwind CSS
- **API**: FastAPI, SQLAlchemy 2.0, Pydantic, Uvicorn
- **Worker**: Python asyncio, MinerU, sentence-transformers
- **Vector DB**: Qdrant (hybrid dense + sparse search)
- **Database**: PostgreSQL 15
- **Queue**: SQS / ElasticMQ
- **Storage**: S3 / MinIO
- **Orchestration**: ECS Fargate, Terraform
- **CI/CD**: GitHub Actions

## Decided

- LLM Provider abstraction: Groq, AWS Bedrock, OpenAI, Anthropic, Local (Ollama/vLLM)
- Embedding model: BAAI/bge-m3 (1024d dense + sparse + ColBERT)
- MinerU tier default: flash (CPU-friendly)
- Auth: ALB CIDR allowlist (Cognito/OIDC placeholder)
- Worker scaling: 0..N based on SQS queue depth

## Scope Overrides

## Forbidden

## Mandated

## Corrections