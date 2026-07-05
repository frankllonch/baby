# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A local-first macOS developer dashboard combining system monitoring (htop/Activity
Monitor style), Homebrew/Docker/npm/pip/uv cleanup tooling, developer environment
diagnostics, and a local-LLM-powered AI assistant (Ollama / LM Studio) with tool access
to mail, calendar, terminal, filesystem, and system state.

The project is named **baby** throughout: env var prefix `baby_`, logger namespace
`baby.*`, exception base class `babyError`, data dir `~/.baby`, frontend/launcher
package names, FastAPI/Tauri window title, and LaunchAgent labels (`ai.baby.backend`,
`ai.baby.ollama`). If you rename again, all of these need to move together, plus the
LaunchAgent **plist filenames** (`launcher/launchagent/ai.baby.*.plist`) — macOS
requires the filename to match the `<Label>` inside it, and `install_login_item.sh` /
`setup_ollama.sh` hardcode the expected filename.

## Commands

### Install
```bash
./scripts/install.sh           # backend venv + frontend node_modules
./scripts/install.sh --tauri   # also installs launcher/ deps + checks for Rust
```

### Run (dev)
```bash
./scripts/dev.sh             # backend (uvicorn --reload :8000) + frontend (vite :5173)
./scripts/dev.sh --tauri     # backend + native Tauri window (requires Rust)
./scripts/dev.sh --backend   # backend only
```

### Backend tests
```bash
./scripts/test.sh                       # installs requirements-dev.txt, runs full suite
./scripts/test.sh -k test_name           # single test, any pytest args pass through
./scripts/test.sh tests/test_ai.py -v
```
Equivalent manual invocation: `cd backend && .venv/bin/pytest`. `asyncio_mode = auto`
is set in `pytest.ini` — no `@pytest.mark.asyncio` needed. Tests hit the ASGI app
directly via `httpx.ASGITransport` (no real network socket); `conftest.py` redirects the
telemetry DB and runtime/audit stores to a temp dir per session so tests never touch
`~/.baby`.

### Frontend
```bash
cd frontend
npm run dev        # vite dev server, proxies /api (incl. WebSocket) to :8000
npm run build      # tsc typecheck + vite build
npm run preview
```
There is no configured lint script — `npm run build`'s `tsc` step is the only static
check.

### Native launcher (Tauri)
```bash
cd launcher
npm run dev        # tauri dev — builds/watches frontend, opens native window
npm run build      # tauri build — produces .app/.dmg
```

### Login item / background services
```bash
./scripts/install_login_item.sh              # installs LaunchAgent, backend starts at login
./scripts/install_login_item.sh --uninstall
./scripts/setup_ollama.sh                     # configures Ollama LaunchAgent
```

### Docker (dev only)
```bash
docker compose -f docker-compose.dev.yml up
```
Note: psutil metrics inside the container reflect container state, not the host — for
real system monitoring, run natively.

## Architecture

### Backend layering (`backend/`)
Strict one-way dependency flow: `api/` → `services/` → (`models/`, `core/`).
- `api/` — FastAPI routers, one file per subsystem, all mounted in `api/router.py`
  under `/api/<name>`. Routers translate HTTP ↔ service calls; no business logic here.
- `services/` — all business logic, grouped by subsystem (`metrics/`, `cleanup/`,
  `devenv/`, `maintenance/`, `homebrew/`, `docker_svc/`, `ai/`, `telemetry/`, `runtime/`).
- `models/` — Pydantic models, one file per domain, shared between API and services.
- `core/` — cross-cutting: `config.py` (pydantic-settings, env prefix `baby_`),
  `logging.py`, `scheduler.py` (APScheduler), `websocket.py` (connection manager),
  `registry.py` (service locator for diagnostics enumeration), `errors.py`.
- `providers/` — AI backend abstraction (`providers/base.py::AIProvider` ABC). Only
  `ollama.py` and `lmstudio.py` exist; cloud providers (OpenAI/Anthropic) are explicitly
  future work and must never be loaded implicitly — see security principles below.

Startup sequence lives in `main.py`'s `lifespan()`: logging → telemetry SQLite store →
persistent audit store → seed in-memory audit deques from that store (so history
survives restarts) → AI memory store → runtime preferences → prune old telemetry →
register services in the `ServiceRegistry` → start the APScheduler jobs.

### Real-time metrics pipeline
`core/scheduler.py` runs two independent APScheduler interval jobs (both
`max_instances=1, coalesce=True` so a slow tick is dropped rather than stacked):
- `collect_and_broadcast` (every `refresh_interval`, default 1s) — collects a metrics
  snapshot via `services/metrics/collector.py` (runs psutil calls via
  `asyncio.to_thread` since `process_iter` takes ~70ms) and pushes it to all connected
  WebSocket clients via `core/websocket.py::manager`.
- `sample_and_store` (every `telemetry_interval`, default 5s) — persists a sample to
  the `telemetry.db` SQLite store for historical charts, reading the last collected
  payload rather than re-invoking psutil.

Frontend consumes the live stream via `useWebSocket`/`useMetrics` hooks into a Zustand
store (`stores/metricsStore.ts`); historical data via `useTelemetry` hitting
`/api/telemetry/range`.

### Maintenance actions: preview → confirm → execute
Every destructive action (Homebrew/Docker/npm/pip/uv/Trash cleanup) follows the same
three-function contract registered in `api/maintenance.py::_REGISTRY`:
`probe()` (is the tool available), `preview()` (inspect-only, returns what *would*
happen), `execute()` (mutates, requires `ConfirmationRequest.confirmed == true` in the
request body — the API rejects execution without it). Every execution is recorded via
`services/maintenance/audit.py`, persisted to the audit SQLite store, and surfaced via
`GET /api/maintenance/audit`. Follow this same pattern for any new destructive action —
the frontend `DiscoveryPanel`/`ActionCard` components assume it.

### AI subsystem (`services/ai/`)
`orchestrator.py::run()` is the entry point for a chat/task request:
1. Gathers structured context concurrently from whichever tools the request names, via
   each `ToolBase` (`services/ai/tools/*.py`: system, filesystem, developer, mail,
   calendar, browser, terminal) — each tool's `gather_context()` never raises; it
   returns `{"error": ...}` so one bad tool doesn't kill the request.
2. Appends user memory context (`services/ai/memory.py`) if any is stored.
3. Builds a system prompt + JSON context blocks and calls the selected
   `AIProvider.complete()`.
4. Records the interaction to `services/ai/audit.py` and appends to recent-tasks memory.

Adding a new tool: subclass `ToolBase` (`services/ai/tools/base.py`), implement
`status()` (must not raise) and `gather_context()` (must not raise), then register it
in `orchestrator.py::_TOOLS`.

Adding a new AI provider: subclass `providers/base.py::AIProvider`, register in
`providers/registry.py`. Invariants enforced by the ABC: `is_available()` must never
raise, and a provider may only talk to its own declared `base_url` — no provider may
reach outside it.

### Frontend structure (`frontend/src/`)
- `pages/` — top-level routed views; `components/sections/` — one component per
  dashboard section (Monitoring, AI, Docker, Homebrew, Maintenance, Git/Node/Python devenv,
  Telemetry, Diagnostics), composed under `SectionWrapper`.
  `components/dashboard|maintenance|telemetry|ai/ui` — the reusable primitives each
  section is built from.
- `hooks/` — one hook per backend subsystem (`useMetrics`, `useAI`, `useDevenv`,
  `useMaintenance`, `useTelemetry`, `useRuntimePrefs`, `useWebSocket`), each wrapping
  `lib/api.ts` + typed models from `types/`.
- `lib/api.ts` — thin fetch wrapper (`api.get/post/put/delete`), throws `ApiError` on
  non-2xx.
- `config/index.ts` — resolves the API/WebSocket base URL by environment: explicit
  `VITE_API_BASE_URL` override → Tauri context (`window.__TAURI_INTERNALS__` present,
  must use absolute `http://localhost:8000` since the page origin is
  `tauri://localhost`) → browser dev mode (relative URL through the Vite proxy). Any
  new fetch/WebSocket code must go through this resolution, not hardcode a base URL.

### Native app shell (`launcher/`)
Tauri v2 wraps the existing FastAPI backend + built React frontend **unmodified** — it
is purely a shell (see `launcher/README.md`, `docs/architecture.md` §6). `main.rs`
walks up from the executable to find the repo root (`find_baby_root`, looks for
`backend/main.py`), and if the backend isn't already listening on `:8000` (e.g. via the
LaunchAgent), spawns `.venv/bin/uvicorn` as a dev-mode fallback and kills it on window
close. In production the LaunchAgent (`ai.baby.backend`, installed by
`scripts/install_login_item.sh`) owns the backend lifecycle instead. `commands.rs`
exposes `check_backend`/`check_ollama` (TCP probes) and `open_data_dir`/`open_logs_dir`
to the frontend via `invoke()`.

## Security principles (from `docs/architecture.md`)
- No cloud AI provider is ever loaded without explicit user configuration
  (`baby_AI_PROVIDER`) — Ollama/LM Studio only, by default.
- CORS origins are always an explicit allowlist (`baby_ALLOWED_ORIGINS`); never a
  wildcard.
- Every AI action and every maintenance execute must be audited before/around
  execution — don't bypass `ai_audit`/`maintenance audit_svc` when adding new
  action paths.
- Destructive maintenance operations must go through preview → explicit confirm →
  execute; never collapse this into a single call.

## Python version constraint
System Python is 3.9.6. The codebase uses 3.10+ union syntax (`X | None`) gated by
`from __future__ import annotations` on every file that uses it, plus
`eval_type_backport` in `requirements.txt` so Pydantic v2 can evaluate the deferred
annotations. Keep both shims when adding new files until the target machine moves to
3.11+ (tracked in `docs/architecture.md` §3) — don't drop one without the other.
