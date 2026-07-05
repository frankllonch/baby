#!/bin/bash
# Baby — development launcher
#
# Usage:
#   ./scripts/dev.sh             # start backend + frontend (browser mode)
#   ./scripts/dev.sh --tauri     # start backend + Tauri native app (requires Rust)
#   ./scripts/dev.sh --backend   # start backend only
#
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

MODE="browser"
if [[ "${1:-}" == "--tauri" ]];   then MODE="tauri";   fi
if [[ "${1:-}" == "--backend" ]]; then MODE="backend";  fi

# ── Backend ───────────────────────────────────────────────────────────────────
echo "Starting baby backend..."
cd "$ROOT/backend"
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --reload &
BACKEND_PID=$!

if [[ "$MODE" == "backend" ]]; then
    echo ""
    echo "  Backend: http://localhost:8000"
    echo ""
    echo "Ctrl+C to stop."
    trap "kill $BACKEND_PID 2>/dev/null; exit 0" INT TERM
    wait
    exit 0
fi

# ── Frontend ──────────────────────────────────────────────────────────────────
cd "$ROOT/frontend"
if [ ! -d "node_modules" ]; then
  npm install
fi

if [[ "$MODE" == "tauri" ]]; then
    # Tauri dev mode: Vite is started by Tauri's beforeDevCommand, but we run
    # it here too so the backend and frontend start together cleanly.
    echo "Starting Tauri native app..."
    cd "$ROOT/launcher"
    if [ ! -d "node_modules" ]; then
        npm install
    fi
    # This starts Vite (via beforeDevCommand) AND the Tauri window.
    npm run dev &
    TAURI_PID=$!
    echo ""
    echo "  Backend: http://localhost:8000"
    echo "  Tauri:   opening native window..."
    echo ""
    echo "Ctrl+C to stop."
    trap "kill $BACKEND_PID $TAURI_PID 2>/dev/null; exit 0" INT TERM
    wait
else
    # Browser mode: start Vite dev server, open browser.
    npm run dev &
    FRONTEND_PID=$!
    echo ""
    echo "  Backend:  http://localhost:8000"
    echo "  Frontend: http://localhost:5173"
    echo ""
    echo "Ctrl+C to stop."
    trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM
    wait
fi
