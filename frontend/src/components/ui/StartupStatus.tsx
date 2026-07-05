import { useEffect, useState } from 'react'
import { api } from '@/lib/api'
import { useAppShell } from '@/hooks/useAppShell'

interface ServiceCheck {
  name: string
  ok: boolean
  message: string
  hint: string | null
}

interface StartupStatusData {
  ok: boolean
  ai_available: boolean
  checks: ServiceCheck[]
  probe_ms: number
}

const NAME_LABEL: Record<string, string> = {
  ollama:       'Ollama',
  lmstudio:     'LM Studio',
  docker:       'Docker',
  data_dir:     'Data dir',
  telemetry_db: 'Telemetry DB',
  audit_db:     'Audit DB',
}

export default function StartupStatus() {
  const [status, setStatus]     = useState<StartupStatusData | null>(null)
  const [dismissed, setDismissed] = useState(false)
  const shell = useAppShell()

  useEffect(() => {
    api.get<StartupStatusData>('/api/runtime/startup').then(setStatus).catch(() => {})
  }, [])

  // When the Rust side emits baby:backend-ready, re-run the backend probe
  useEffect(() => {
    if (shell.backend?.available && !status) {
      api.get<StartupStatusData>('/api/runtime/startup').then(setStatus).catch(() => {})
    }
  }, [shell.backend?.available, status])

  if (dismissed) return null

  // Collect issues from the backend startup endpoint
  const backendIssues = (status?.checks ?? []).filter(
    c => !c.ok && ['ollama', 'lmstudio', 'docker'].includes(c.name)
  )

  // In Tauri mode, also surface native-level backend unreachability
  const nativeBackendDown = shell.isTauri && shell.backend !== null && !shell.backend.available
  const nativeOllamaDown  = shell.isTauri && shell.ollama  !== null && !shell.ollama.available

  const hasAnything = backendIssues.length > 0 || nativeBackendDown

  // If nothing to show, render nothing
  if (!hasAnything && !nativeOllamaDown) return null

  return (
    <div className="border border-baby-amber/30 rounded-sm p-3 space-y-2 text-[9px]">
      <div className="flex items-center justify-between gap-4">
        <span className="text-baby-amber tracking-widest uppercase">Service status</span>
        <div className="flex items-center gap-3">
          {shell.isTauri && (
            <button
              onClick={shell.refresh}
              className="text-baby-dim/40 hover:text-baby-dim font-mono"
            >
              RETRY
            </button>
          )}
          <button
            onClick={() => setDismissed(true)}
            className="text-baby-dim/40 hover:text-baby-dim"
          >
            ✕
          </button>
        </div>
      </div>

      <div className="space-y-1.5">
        {/* Native backend unreachable (Tauri only) */}
        {nativeBackendDown && (
          <Row
            name="baby backend"
            ok={false}
            hint={shell.backend?.hint ?? 'Run: ./scripts/dev.sh or install the login item'}
          />
        )}

        {/* Ollama (shown from native check; augments backend endpoint result) */}
        {nativeOllamaDown && (
          <Row
            name="Ollama"
            ok={false}
            hint={shell.ollama?.hint ?? 'Install: brew install ollama  →  ollama serve'}
          />
        )}

        {/* Backend-reported issues (only shown when backend is reachable) */}
        {!nativeBackendDown && backendIssues.map(c => (
          <Row
            key={c.name}
            name={NAME_LABEL[c.name] ?? c.name}
            ok={false}
            hint={c.hint}
          />
        ))}
      </div>

      {status && (
        <div className="text-baby-dim/30">backend probed in {status.probe_ms}ms</div>
      )}
    </div>
  )
}

function Row({ name, ok, hint }: { name: string; ok: boolean; hint?: string | null }) {
  return (
    <div className="flex items-start gap-2">
      <span className={`w-1.5 h-1.5 rounded-full mt-0.5 shrink-0 ${ok ? 'bg-baby-green' : 'bg-baby-amber'}`} />
      <div className="min-w-0">
        <span className="text-baby-text">{name}</span>
        <span className="text-baby-dim/50"> — {ok ? 'running' : 'not running'}</span>
        {hint && <div className="text-baby-dim/40 font-mono mt-0.5 break-all">{hint}</div>}
      </div>
    </div>
  )
}
