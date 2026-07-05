# baby AI — Architecture Decisions (Phase 1)

## 1. Project identity

baby AI is a **local-first machine operations console**, not a chatbot.
AI is one subsystem inside a larger system-monitoring and maintenance platform.
The design principle is: every AI action must be visible, logged, and reversible.

---

## 2. Stack rationale

| Layer | Choice | Reason |
|---|---|---|
| Backend runtime | Python + FastAPI | Psutil integration, async support, rapid iteration |
| Real-time | WebSocket (FastAPI native) | Low-latency metric push; avoids polling |
| Scheduling | APScheduler | Simple interval jobs; no Celery overhead for single-machine use |
| Frontend | React + Vite + Tailwind | Component model suits dashboards; Tailwind scales the design system |
| State | Zustand | Minimal boilerplate; well-suited to a single global metrics stream |
| Config | pydantic-settings | Typed settings, `.env` loading, env var override — no magic |

---

## 3. Python version and compatibility

The system Python is **3.9.6**.  The codebase uses Python 3.10+ type syntax
(`X | None`, `list[X]`) with two compatibility shims:

- `from __future__ import annotations` on all files using union syntax
- `eval_type_backport` in `requirements.txt` so Pydantic v2 can evaluate deferred annotations

**Future:** When the target machine is upgraded to Python 3.11+, both shims can be
removed in a single pass without touching any logic.

---

## 4. AI provider architecture

Providers are isolated behind `providers/base.py::AIProvider` (ABC).

```
providers/
  base.py         AIProvider ABC + request/response dataclasses
  registry.py     ProviderRegistry — holds instances, probes availability
  ollama.py       OllamaProvider (Phase 1: availability probe; Phase 2: full API)
  lmstudio.py     LMStudioProvider (Phase 1: availability probe; Phase 2: full API)
  # Phase 3+
  # openai.py     OpenAIProvider
  # anthropic.py  AnthropicProvider
```

**Invariants enforced by the ABC:**
- `is_available()` must not raise; return `False` on any failure
- `list_models()` and `complete()` may raise `ProviderError`
- No provider may talk to any host outside its declared `base_url`

Cloud providers (OpenAI, Anthropic) are explicitly Phase 3+.
They will never be loaded unless the user explicitly configures `baby_AI_PROVIDER`.

---

## 5. Graceful degradation

Telemetry capabilities that are unavailable on a given machine are documented,
not silently omitted.  The `/api/diagnostics/capabilities` endpoint returns
a `CapabilityStatus` for each source:

| Status | Meaning |
|---|---|
| `available` | Working normally |
| `degraded` | Present but returning partial data (e.g. GPU via ioreg) |
| `unavailable` | Not supported; a `reason` is provided |

Known limitations on macOS via psutil:
- `cpu_temperature`: not exposed on Apple Silicon; psutil has no sensor API on macOS
- `gpu`: available via `ioreg` on Apple Silicon only; best-effort

---

## 6. Native macOS app shell — Tauri (Phase 2+)

See `launcher/README.md` for the full decision.

Summary: Tauri wraps the existing FastAPI backend as a sidecar process and
serves the compiled React frontend via WKWebView.  The existing backend and
frontend code are **not modified** by the launcher.

---

## 7. Historical storage (Phase 3+)

SQLite via SQLModel will store metric history for trend analysis.
Design constraints:
- Local file only; no cloud sync by default
- WAL mode for concurrent reads during WebSocket writes
- Retention policy configurable (`baby_RETENTION_DAYS`)
- The metrics WebSocket stream feeds a background writer; no change to API shape

---

## 8. Logging

| Environment | Format | Destination |
|---|---|---|
| `dev` | Human-readable with colour | stdout |
| `prod` | JSON (one object per line) | stdout (redirect to file or log aggregator) |

Logger names follow `baby.<subsystem>` (e.g. `baby.providers.ollama`).
Third-party loggers (`uvicorn.access`, `apscheduler`) are suppressed to WARNING.

---

## 9. Security principles

- No cloud dependency loaded without explicit user configuration
- All destructive operations require explicit confirmation in the UI
- Every AI action is logged to `baby.ai` logger before execution
- No credentials or tokens are stored in the database or logs
- CORS origins are explicit (`baby_ALLOWED_ORIGINS`); wildcard never used

---

## 10. Phase roadmap

| Phase | Focus |
|---|---|
| 1 | Architecture, foundations, logging, config, provider interfaces, tests, Docker dev |
| 2 | Tauri launcher; Ollama + LM Studio full integration; AI panel skeleton |
| 3 | Historical storage (SQLite); trend charts; health score history |
| 4 | Cloud AI providers (opt-in); AI-assisted diagnostics |
| 5 | Developer tools (git, terminal, calendar) integrations |
