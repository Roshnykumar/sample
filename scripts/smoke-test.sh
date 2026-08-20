#!/usr/bin/env bash
# Quick manual check — requires kubectl access to relay namespace
set -euo pipefail

INGEST_ID="${1:-EC-REM690-Y}"
SIDE="${2:-both}"

cd "$(dirname "$0")/.."
source .venv/bin/activate 2>/dev/null || true

echo "=== Discover ==="
python -m src.cli discover "$INGEST_ID"

echo ""
echo "=== Diagnose ==="
python -m src.cli diagnose "$INGEST_ID" --side "$SIDE"

echo ""
echo "=== Restart (dry-run) ==="
python -m src.cli restart "$INGEST_ID" --side "$SIDE" --dry-run
