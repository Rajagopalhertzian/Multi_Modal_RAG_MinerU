#!/bin/bash
set -euo pipefail

# Script to build and push Docker images to ECR
# Usage: ./scripts/push-ecr.sh [environment] [tag]

ENVIRONMENT="${1:-staging}"
TAG="${2:-latest}"
AWS_REGION="${AWS_REGION:-us-east-1}"
AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID:-$(aws sts get-caller-identity --query Account --output text)}"
ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

echo "Building and pushing images for ${ENVIRONMENT} with tag ${TAG}"

# Login to ECR
aws ecr get-login-password --region "${AWS_REGION}" | docker login --username AWS --password-stdin "${ECR_REGISTRY}"

# Build and push API
echo "Building API image..."
docker build \
  -f infra/docker/Dockerfile.api \
  -t "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-api:${TAG}" \
  -t "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-api:latest" \
  .

docker push "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-api:${TAG}"
docker push "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-api:latest"

# Build and push Web
echo "Building Web image..."
docker build \
  -f infra/docker/Dockerfile.web \
  -t "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-web:${TAG}" \
  -t "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-web:latest" \
  .

docker push "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-web:${TAG}"
docker push "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-web:latest"

# Build and push Worker
echo "Building Worker image..."
docker build \
  -f infra/docker/Dockerfile.worker \
  -t "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-worker:${TAG}" \
  -t "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-worker:latest" \
  .

docker push "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-worker:${TAG}"
docker push "${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-worker:latest"

echo "All images pushed successfully!"
echo "API: ${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-api:${TAG}"
echo "Web: ${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-web:${TAG}"
echo "Worker: ${ECR_REGISTRY}/mmrag-${ENVIRONMENT}-worker:${TAG}"