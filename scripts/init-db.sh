#!/bin/bash
set -euo pipefail

# Database initialization script
# Usage: ./scripts/init-db.sh [local|aws] [environment]

MODE="${1:-local}"
ENVIRONMENT="${2:-development}"

if [[ "${MODE}" == "local" ]]; then
    DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/mmrag"
elif [[ "${MODE}" == "aws" ]]; then
    if [[ -z "${DB_ENDPOINT:-}" ]]; then
        echo "DB_ENDPOINT environment variable required for AWS mode"
        exit 1
    fi
    DATABASE_URL="postgresql+asyncpg://${DB_USER}:${DB_PASSWORD}@${DB_ENDPOINT}/${DB_NAME}"
else
    echo "Usage: $0 {local|aws} [environment]"
    exit 1
fi

export DATABASE_URL

echo "Initializing database for ${ENVIRONMENT}..."

# Run migrations
cd backend
poetry run alembic upgrade head

echo "Database initialized successfully!"