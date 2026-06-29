#!/bin/bash
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "Installing Forge backend dependencies..."
cd "$ROOT/backend"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

echo "Installing Forge frontend dependencies..."
cd "$ROOT/frontend"
npm install

echo "Done. Run ./scripts/dev.sh to start."
