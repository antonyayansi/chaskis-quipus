#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/frontend/public/data"
cp -f "$ROOT"/results/*.json "$ROOT/frontend/public/data/"
echo "Synced results → frontend/public/data"
