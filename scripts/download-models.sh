#!/bin/bash
set -euo pipefail

# Script to download MinerU models
# Usage: ./scripts/download-models.sh [output_dir]

OUTPUT_DIR="${1:-./models}"
MINERU_HOME="${MINERU_HOME:-${OUTPUT_DIR}}"

echo "Downloading MinerU models to ${MINERU_HOME}..."

mkdir -p "${MINERU_HOME}"

# Use MinerU's built-in model downloader
docker run --rm \
  -v "$(realpath ${MINERU_HOME}):/models" \
  -e MINERU_HOME=/models \
  ghcr.io/opendatalab/mineru:latest \
  python -c "
from mineru.utils import download_models
download_models()
print('Models downloaded successfully!')
"

echo "Models downloaded to ${MINERU_HOME}"
ls -la "${MINERU_HOME}"