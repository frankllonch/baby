# Forge — Developer Dashboard

Mission Control for developers. A modern macOS dashboard combining htop, Activity Monitor, Homebrew management, Docker maintenance, and developer tooling.

## Stack

- **Backend**: Python 3.12 · FastAPI · psutil · APScheduler
- **Frontend**: React · TypeScript · Vite · TailwindCSS · Recharts · Framer Motion

## Quick Start

```bash
./scripts/dev.sh
```

- Backend:  http://localhost:8000
- Frontend: http://localhost:5173

## Manual Setup

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Project Layout

```
backend/
  api/          REST endpoints + WebSocket
  core/         Config, scheduler, WebSocket manager
  models/       Pydantic models
  services/     Business logic (metrics, cleanup, homebrew, docker, health)
frontend/
  src/
    components/ Reusable UI components (gauges, cards, tables)
    hooks/      React hooks (WebSocket, metrics)
    pages/      Page-level views
    stores/     Zustand state
    types/      TypeScript interfaces
scripts/        Dev and install scripts
```
