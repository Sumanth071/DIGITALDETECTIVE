#!/usr/bin/env bash
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

echo "=== GeoTraceAI: An Intelligent AI System Using OSINT Tools for Image Geolocation and Deepfake Detection ==="

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "[+] Created .env from .env.example"
fi

if [ ! -d "backend/.venv" ]; then
  echo "[*] Creating Python virtual environment..."
  python3 -m venv backend/.venv
  backend/.venv/bin/python -m pip install -r backend/requirements.txt
fi

echo "[*] Running database migrations..."
(cd backend && .venv/bin/python -m alembic upgrade head)

if [ ! -d "frontend/node_modules" ]; then
  echo "[*] Installing frontend packages..."
  (cd frontend && npm install)
fi

cleanup() {
  echo ""
  echo "[*] Stopping servers..."
  kill $BACK_PID $FRONT_PID 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "[*] Starting FastAPI backend on http://127.0.0.1:8000 ..."
(cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACK_PID=$!

echo "[*] Starting Vite frontend on http://127.0.0.1:5173 ..."
(cd frontend && npm run dev -- --host 127.0.0.1 --port 5173) &
FRONT_PID=$!

echo "[+] GeoTraceAI is live at http://127.0.0.1:5173/ (Press Ctrl+C to stop)"
wait
