#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/backend"

if [ ! -d ".venv" ]; then
  echo "[1/3] Membuat virtual environment Python..."
  python3 -m venv .venv
fi

if ! .venv/bin/python -c "import fastapi, uvicorn, pydantic" >/dev/null 2>&1; then
  echo "[2/3] Memasang dependensi backend..."
  .venv/bin/pip install -r requirements.txt
fi

echo "[3/3] Menjalankan WasteLess AI di http://127.0.0.1:8000 ..."
if command -v xdg-open >/dev/null 2>&1; then
  (sleep 2 && xdg-open "http://127.0.0.1:8000" >/dev/null 2>&1) &
elif command -v open >/dev/null 2>&1; then
  (sleep 2 && open "http://127.0.0.1:8000" >/dev/null 2>&1) &
fi

exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
