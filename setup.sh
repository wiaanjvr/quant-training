#!/usr/bin/env bash
# One-off setup: backend environment, the sandbox interpreter with its controlled library set, and the client.
set -euo pipefail
cd "$(dirname "$0")"

command -v uv >/dev/null || { echo "uv is required: https://docs.astral.sh/uv/"; exit 1; }
command -v npm >/dev/null || { echo "Node.js and npm are required."; exit 1; }

echo "== Backend environment"
(cd backend && uv sync --python 3.12)

echo "== Sandbox interpreter (the libraries player code may import)"
[ -d backend/sandbox/.venv ] || uv venv backend/sandbox/.venv --python 3.12
uv pip install --python backend/sandbox/.venv/bin/python -r backend/sandbox/requirements.txt
# Player code runs with -B (no bytecode writes), so compile the libraries once now.
backend/sandbox/.venv/bin/python -m compileall -q backend/sandbox/.venv/lib >/dev/null 2>&1 || true

echo "== Client"
(cd frontend && npm install)

echo "Done. Run ./dev.sh and open http://localhost:5173"
