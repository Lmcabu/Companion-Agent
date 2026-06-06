#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../backend"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
else
  source .venv/bin/activate
fi
lsof -ti:8000 | xargs kill -9 2>/dev/null || true
echo "Starting Companion Agent API on http://127.0.0.1:8000"
exec uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
