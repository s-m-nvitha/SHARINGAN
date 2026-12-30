#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "============================================"
echo "  SHARINGAN - Setup and Launch (macOS/Linux)"
echo "============================================"

if [ ! -x ".venv/bin/python" ]; then
  echo "[1/4] Creating Python virtual environment..."
  python3 -m venv .venv
else
  echo "[1/4] Virtual environment found."
fi

echo "[2/4] Installing/verifying Python dependencies..."
.venv/bin/python -m pip install --quiet -r requirements.txt

if [ ! -f "frontend/dist/index.html" ]; then
  echo "[3/4] Building frontend bundle..."
  if command -v npm >/dev/null 2>&1; then
    (cd frontend && ([ -d node_modules ] || npm install) && npm run build)
  else
    echo "WARNING: npm not found. Install Node.js 18+ and run: cd frontend && npm install && npm run build"
  fi
else
  echo "[3/4] Frontend bundle already built."
fi

echo "[4/4] Starting SHARINGAN at http://127.0.0.1:8000 ..."
export SHARINGAN_OPEN_BROWSER=1
.venv/bin/python app.py
