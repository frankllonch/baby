# baby AI — Native macOS Launcher

## Decision: Tauri (Phase 2+)

**Chosen approach: Tauri**

Reasons over Electron:
- Bundle size: ~5 MB vs ~120 MB (Electron ships Chromium)
- Memory: uses macOS's built-in WKWebView instead of a second browser engine
- Rust sidecar management: clean APIs for spawning and monitoring the Python backend process
- Native macOS integration: menu bar icon, dock badge, system notifications via macOS APIs
- Security model: Tauri's allowlist is explicit and auditable

Reasons over a plain `.app` shell script:
- Handles backend lifecycle (start/stop/crash-restart) reliably
- Proper macOS app bundle with code signing support
- Distributable via `.dmg` without manual terminal steps

## What this directory will contain (Phase 2)

```
launcher/
  src-tauri/
    src/
      main.rs        - Tauri app + sidecar spawn logic for the Python backend
      commands.rs    - Tauri commands exposed to the frontend (open log, etc.)
    tauri.conf.json  - Bundle config, permissions, sidecar allowlist
    Cargo.toml
  package.json       - Wraps the existing frontend build
```

## How it will work

1. Tauri bundles the compiled frontend (`frontend/dist/`) as static assets.
2. At launch, the Tauri `main.rs` spawns `uvicorn` (or a compiled Python binary)
   as a sidecar process, waits for the backend to be healthy, then opens the WebView.
3. On quit, the sidecar is terminated cleanly.
4. The existing FastAPI backend and React frontend are **unchanged** — Tauri is purely
   an app shell, not a rewrite.

## Phase 1 status

Stub only.  The current native launch method is `scripts/dev.sh`.
