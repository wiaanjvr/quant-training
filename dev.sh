#!/usr/bin/env bash
# Start the QUANTUM game server (:8765) and the client (:5173). Ctrl+C stops both.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x backend/sandbox/.venv/bin/python ] || [ ! -d frontend/node_modules ]; then
  ./setup.sh
fi

for port in 8765 5173; do
  if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $port is already in use: the game may already be running. Open http://localhost:5173"
    echo "To stop it: pkill -f 'uvicorn app.main:app'; pkill -f vite"
    exit 1
  fi
done

export QUANTUM_DEBUG="${QUANTUM_DEBUG:-0}"
(cd backend && uv run uvicorn app.main:app --host 127.0.0.1 --port 8765) &
BACKEND=$!
trap 'kill $BACKEND 2>/dev/null || true' EXIT
(cd frontend && npm run dev)
