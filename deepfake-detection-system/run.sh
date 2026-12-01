#!/usr/bin/env bash
# =====================================================================
# Single-Command Full-Stack Runner (Linux / macOS)
# Starts both the DeepShield FastAPI Backend and VERITAS Next.js Frontend
# Usage:
#   chmod +x run.sh
#   ./run.sh
#   ./run.sh --download-models   # Also downloads Hugging Face PyTorch weights
# =====================================================================
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

# Load root .env if present
if [ -f "$ROOT_DIR/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT_DIR/.env"
  set +a
fi

PORT="${PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"

echo "====================================================================="
echo "  VERITAS + DeepShield — Full-Stack Deepfake Detection System"
echo "====================================================================="

# 1. Setup Backend Python Environment
cd "$BACKEND_DIR"
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
fi

PYTHON_CMD="python3"
if ! command -v python3 >/dev/null 2>&1; then
  PYTHON_CMD="python"
fi

if [ ! -d ".venv" ]; then
  echo "[1/4] Creating Python virtual environment in backend/.venv ..."
  $PYTHON_CMD -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
echo "[2/4] Installing Python backend dependencies ..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

if [[ "$*" == *"--download-models"* ]]; then
  echo "[Models] Installing PyTorch + Hugging Face Transformers and downloading weights ..."
  pip install torch transformers -q
  python run.py --download-models
fi

# 2. Setup Frontend Node Environment
cd "$FRONTEND_DIR"
if [ ! -f ".env.local" ] && [ -f ".env.example" ]; then
  cp .env.example .env.local
fi

if [ ! -d "node_modules" ]; then
  echo "[3/4] Installing Next.js frontend dependencies (npm install) ..."
  npm install
else
  echo "[3/4] Frontend node_modules already present."
fi

# 3. Start Backend & Frontend Together
cleanup() {
  echo ""
  echo "Shutting down backend and frontend servers..."
  if [ -n "${BACKEND_PID:-}" ]; then
    kill "$BACKEND_PID" 2>/dev/null || true
  fi
  if [ -n "${FRONTEND_PID:-}" ]; then
    kill "$FRONTEND_PID" 2>/dev/null || true
  fi
  exit 0
}
trap cleanup SIGINT SIGTERM

echo "[4/4] Launching FastAPI Backend (port $PORT) and Next.js UI (port $FRONTEND_PORT) ..."
cd "$BACKEND_DIR"
python run.py &
BACKEND_PID=$!

cd "$FRONTEND_DIR"
npm run dev -- -p "$FRONTEND_PORT" &
FRONTEND_PID=$!

echo "====================================================================="
echo "  Frontend UI : http://localhost:$FRONTEND_PORT"
echo "  Backend API : http://localhost:$PORT"
echo "  Swagger Docs: http://localhost:$PORT/docs"
echo "  Press Ctrl+C to stop both servers."
echo "====================================================================="

wait
