import { useCallback, useEffect, useState } from 'react'
import { config } from '@/config'

// ── Types ─────────────────────────────────────────────────────────────────────

export interface NativeServiceStatus {
  available: boolean
  message: string
  hint: string | null
}

export interface AppShell {
  /** True when running inside the Tauri native app. */
  isTauri: boolean
  backend: NativeServiceStatus | null
  ollama:  NativeServiceStatus | null
  /** Open ~/.baby in Finder. No-op in browser mode. */
  openDataDir: () => void
  /** Open ~/Library/Logs in Finder. No-op in browser mode. */
  openLogsDir: () => void
  /** Re-run all native startup checks. */
  refresh: () => void
}

// ── Tauri invoke helper ───────────────────────────────────────────────────────
// We dynamically import @tauri-apps/api so this module is safe to load in
// browser mode where the package may not be installed or bundled.

async function invoke<T>(cmd: string): Promise<T> {
  const { invoke: _invoke } = await import('@tauri-apps/api/core')
  return _invoke<T>(cmd)
}

async function tauriListen(event: string, cb: (payload: unknown) => void): Promise<() => void> {
  const { listen } = await import('@tauri-apps/api/event')
  return listen(event, (e) => cb(e.payload))
}

// ── Hook ──────────────────────────────────────────────────────────────────────

export function useAppShell(): AppShell {
  const [backend, setBackend] = useState<NativeServiceStatus | null>(null)
  const [ollama,  setOllama]  = useState<NativeServiceStatus | null>(null)

  const runChecks = useCallback(async () => {
    if (!config.isTauri) return
    try {
      const [b, o] = await Promise.all([
        invoke<NativeServiceStatus>('check_backend'),
        invoke<NativeServiceStatus>('check_ollama'),
      ])
      setBackend(b)
      setOllama(o)
    } catch (e) {
      // If invoke fails we're probably in browser mode despite isTauri=true edge case
    }
  }, [])

  useEffect(() => {
    if (!config.isTauri) return
    runChecks()

    // Re-check when the Rust side reports the backend became ready
    let unlisten: (() => void) | undefined
    tauriListen('baby:backend-ready', () => runChecks()).then(fn => {
      unlisten = fn
    })
    return () => { unlisten?.() }
  }, [runChecks])

  const openDataDir = useCallback(() => {
    if (!config.isTauri) return
    invoke('open_data_dir').catch(console.error)
  }, [])

  const openLogsDir = useCallback(() => {
    if (!config.isTauri) return
    invoke('open_logs_dir').catch(console.error)
  }, [])

  return {
    isTauri: config.isTauri,
    backend,
    ollama,
    openDataDir,
    openLogsDir,
    refresh: runChecks,
  }
}
