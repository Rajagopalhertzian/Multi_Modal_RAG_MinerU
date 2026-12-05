# Folio — Multimodal RAG with MinerU
# Makefile for common development tasks

.PHONY: help dev dev-gpu stop restart logs status health test test-backend test-frontend test-e2e lint format typecheck build push deploy-local deploy-aws clean

# Default target
help:
	@echo "Folio — Multimodal RAG with MinerU"
	@echo ""
	@echo "Usage: make <target>"
	@echo ""
	@echo "Development:"
	@echo "  make dev           Start local stack (CPU mode)"
	@echo "  make dev-gpu       Start local stack with GPU support"
	@echo "  make stop          Stop all services"
	@echo "  make restart       Restart all services"
	@echo "  make logs          View all logs"
	@echo "  make logs-api      View API logs"
	@echo "  make logs-worker   View worker logs"
	@echo "  make logs-web      View web logs"
	@echo "  make status        Check service status"
	@echo "  make health        Run health checks"
	@echo ""
	@echo "Testing:"
	@echo "  make test          Run all tests"
	@echo "  make test-backend  Run backend tests"
	@echo "  make test-frontend Run frontend tests"
	@echo "  make test-e2e      Run E2E tests"
	@echo "  make lint          Run linters"
	@echo "  make format        Format code"
	@echo "  make typecheck     Run type checking"
	@echo ""
	@echo "Building:"
	@echo "  make build         Build all Docker images"
	@echo "  make build-api     Build API image"
	@echo "  make build-web     Build Web image"
	@echo "  make build-worker  Build Worker image"
	@echo "  make push          Push images to ECR (requires env: ENV, TAG)"
	@echo ""
	@echo "Deployment:"
	@echo "  make deploy-local  Deploy locally (alias for dev)"
	@echo "  make deploy-aws    Deploy to AWS (requires terraform init)"
	@echo "  make init-db       Initialize database"
	@echo "  make download-models Download MinerU models"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean         Stop and remove containers, networks"
	@echo "  make clean-all     Remove everything including volumes and images"

# Development
dev:
	./scripts/deploy-local.sh start

dev-gpu:
	./scripts/deploy-local.sh start --gpu

stop:
	./scripts/deploy-local.sh stop

restart:
	./scripts/deploy-local.sh restart

logs:
	./scripts/deploy-local.sh logs

logs-api:
	./scripts/deploy-local.sh logs api

logs-worker:
	./scripts/deploy-local.sh logs worker

logs-web:
	./scripts/deploy-local.sh logs web

status:
	./scripts/deploy-local.sh status

health:
	./scripts/deploy-local.sh health

# Testing
test: test-backend test-frontend

test-backend:
	cd backend && poetry run pytest -v --cov=app --cov-report=term-missing

test-frontend:
	cd frontend && npm test

test-e2e:
	cd frontend && npm run test:e2e

lint:
	cd backend && poetry run ruff check .
	cd frontend && npm run lint

format:
	cd backend && poetry run ruff format .
	cd frontend && npm run format

typecheck:
	cd backend && poetry run mypy app
	cd frontend && npm run typecheck

# Building
build: build-api build-web build-worker

build-api:
	docker build -f infra/docker/Dockerfile.api -t mmrag-api:latest .

build-web:
	docker build -f infra/docker/Dockerfile.web -t mmrag-web:latest .

build-worker:
	docker build -f infra/docker/Dockerfile.worker -t mmrag-worker:latest .

push:
	@if [ -z "$(ENV)" ] || [ -z "$(TAG)" ]; then \
		echo "Usage: make push ENV=prod TAG=v1.0.0"; \
		exit 1; \
	fi
	./scripts/push-ecr.sh $(ENV) $(TAG)

# Deployment
deploy-local: dev

deploy-aws:
	cd infra/terraform && terraform init && terraform apply

init-db:
	./scripts/init-db.sh local

download-models:
	./scripts/download-models.sh

# Cleanup
clean:
	./scripts/deploy-local.sh stop
	docker compose -f infra/docker/compose.yml down --remove-orphans

clean-all:
	./scripts/deploy-local.sh stop
	docker compose -f infra/docker/compose.yml down -v --remove-orphans
	docker rmi $$(docker images -q mmrag*) 2>/dev/null || true
	docker volume prune -f

# Database operations
db-shell:
	docker exec -it mmrag-postgres psql -U postgres -d mmrag

db-backup:
	docker exec mmrag-postgres pg_dump -U postgres mmrag > backup_$$(date +%Y%m%d_%H%M%S).sql

db-restore:
	@if [ -z "$(FILE)" ]; then \
		echo "Usage: make db-restore FILE=backup.sql"; \
		exit 1; \
	fi
	cat $(FILE) | docker exec -i mmrag-postgres psql -U postgres -d mmrag

# Terraform
tf-init:
	cd infra/terraform && terraform init

tf-plan:
	cd infra/terraform && terraform plan

tf-apply:
	cd infra/terraform && terraform apply

tf-destroy:
	cd infra/terraform && terraform destroy

tf-output:
	cd infra/terraform && terraform output