#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVER_PYTHON="$ROOT_DIR/server/venv/bin/python"

if [[ ! -x "$SERVER_PYTHON" ]]; then
  echo "The server environment is missing. Run these commands first:"
  echo "  cd \"$ROOT_DIR/server\""
  echo "  python3 -m venv venv"
  echo "  source venv/bin/activate"
  echo "  pip install -r requirements.txt"
  exit 1
fi

"$SERVER_PYTHON" "$ROOT_DIR/server/app.py" &
SERVER_PID=$!

cleanup() {
  kill "$SERVER_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

cd "$ROOT_DIR/client"
npm run dev -- --host 127.0.0.1
