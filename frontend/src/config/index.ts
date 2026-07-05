// ── API base URL ──────────────────────────────────────────────────────────────
//
// Priority order:
//   1. VITE_API_BASE_URL env var — explicit override (remote server, Docker, etc.)
//   2. Tauri native app context — frontend is served from tauri://localhost so
//      relative URLs won't reach the backend; use absolute localhost URL instead.
//   3. Browser dev mode — relative URL, routed through the Vite proxy to :8000.
//
// Detection: Tauri v2 injects `window.__TAURI_INTERNALS__` into the WebView.
// This is checked lazily (not at import time) so SSR/test environments are safe.

function isTauri(): boolean {
  return typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window
}

function getApiBase(): string {
  const override = import.meta.env.VITE_API_BASE_URL as string | undefined
  if (override) return override
  // In Tauri the page origin is tauri://localhost — must use absolute backend URL.
  if (isTauri()) return 'http://localhost:8000'
  // Browser dev mode: relative URLs pass through the Vite proxy.
  return ''
}

const API_BASE = getApiBase()

// ── WebSocket base ────────────────────────────────────────────────────────────

function getWsBase(): string {
  if (API_BASE) return API_BASE.replace(/^http/, 'ws')
  // Tauri: always direct connection even if API_BASE resolution runs before
  // the DOM is ready (belt-and-suspenders check).
  if (isTauri()) return 'ws://localhost:8000'
  if (typeof window !== 'undefined') {
    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    return `${proto}://${window.location.host}`
  }
  return 'ws://localhost:8000'
}

const WS_BASE = getWsBase()

export const config = {
  apiBase: API_BASE,
  wsBase: WS_BASE,
  isTauri: isTauri(),
  ws: {
    metricsUrl: `${WS_BASE}/api/metrics/ws`,
    reconnectDelayMs: 2000,
  },
} as const
