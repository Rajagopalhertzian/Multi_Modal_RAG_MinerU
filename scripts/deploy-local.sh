#!/bin/bash
set -euo pipefail

# Local deployment script for development
# Usage: ./scripts/deploy-local.sh [start|stop|restart|logs|status]

COMMAND="${1:-start}"
COMPOSE_FILE="infra/docker/compose.yml"
GPU_COMPOSE_FILE="infra/docker/compose.gpu.yml"
ENV_FILE=".env"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_env_file() {
    if [[ ! -f "${ENV_FILE}" ]]; then
        log_warn ".env file not found. Creating from .env.example..."
        cp .env.example "${ENV_FILE}"
        log_warn "Please edit .env with your API keys before continuing!"
        exit 1
    fi
}

download_models() {
    log_info "Downloading MinerU models..."
    docker run --rm \
      -v "$(pwd)/models:/models" \
      -e MINERU_HOME=/models \
      ghcr.io/opendatalab/mineru:latest \
      python -c "from mineru.utils import download_models; download_models()"
}

start_services() {
    check_env_file

    log_info "Starting local development stack..."

    # Create necessary directories
    mkdir -p models data/postgres data/qdrant data/minio data/elasticmq

    # Check if GPU compose should be used
    if [[ "${USE_GPU:-false}" == "true" ]] || [[ "${1:-}" == "--gpu" ]]; then
        log_info "Starting with GPU support..."
        docker compose -f "${COMPOSE_FILE}" -f "${GPU_COMPOSE_FILE}" up -d --build
    else
        log_info "Starting in CPU mode (use --gpu for GPU support)..."
        docker compose -f "${COMPOSE_FILE}" up -d --build
    fi

    log_info "Waiting for services to be healthy..."
    sleep 10

    # Check service health
    check_health

    log_info "Local deployment started successfully!"
    log_info "Web UI: http://localhost:8080"
    log_info "API Docs: http://localhost:8000/docs"
    log_info "MinIO Console: http://localhost:9001"
    log_info "Qdrant Dashboard: http://localhost:6333/dashboard"
}

check_health() {
    log_info "Checking service health..."

    # Wait for API
    for i in {1..30}; do
        if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
            log_info "API is healthy"
            break
        fi
        if [[ $i -eq 30 ]]; then
            log_error "API health check failed"
            return 1
        fi
        sleep 2
    done

    # Wait for Web
    for i in {1..15}; do
        if curl -sf http://localhost:8080/health > /dev/null 2>&1; then
            log_info "Web is healthy"
            break
        fi
        if [[ $i -eq 15 ]]; then
            log_warn "Web health check failed (may still be starting)"
        fi
        sleep 2
    done

    # Wait for Qdrant
    for i in {1..15}; do
        if curl -sf http://localhost:6333/healthz > /dev/null 2>&1; then
            log_info "Qdrant is healthy"
            break
        fi
        if [[ $i -eq 15 ]]; then
            log_warn "Qdrant health check failed"
        fi
        sleep 2
    done
}

stop_services() {
    log_info "Stopping local development stack..."
    docker compose -f "${COMPOSE_FILE}" -f "${GPU_COMPOSE_FILE}" down
    log_info "Services stopped"
}

restart_services() {
    stop_services
    start_services
}

show_logs() {
    SERVICE="${2:-}"
    if [[ -n "${SERVICE}" ]]; then
        docker compose -f "${COMPOSE_FILE}" -f "${GPU_COMPOSE_FILE}" logs -f "${SERVICE}"
    else
        docker compose -f "${COMPOSE_FILE}" -f "${GPU_COMPOSE_FILE}" logs -f
    fi
}

show_status() {
    docker compose -f "${COMPOSE_FILE}" -f "${GPU_COMPOSE_FILE}" ps
}

case "${COMMAND}" in
    start)
        start_services "${2:-}"
        ;;
    stop)
        stop_services
        ;;
    restart)
        restart_services
        ;;
    logs)
        show_logs "${@}"
        ;;
    status)
        show_status
        ;;
    health)
        check_health
        ;;
    download-models)
        download_models
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|logs|status|health|download-models} [--gpu]"
        echo ""
        echo "Commands:"
        echo "  start [--gpu]     - Start all services (add --gpu for GPU support)"
        echo "  stop              - Stop all services"
        echo "  restart [--gpu]   - Restart all services"
        echo "  logs [service]    - Show logs (optionally for specific service)"
        echo "  status            - Show service status"
        echo "  health            - Check service health"
        echo "  download-models   - Download MinerU models to local volume"
        exit 1
        ;;
esac