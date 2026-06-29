import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'

interface Action {
  id: string
  label: string
  endpoint: string
  dangerous?: boolean
}

interface Result {
  success: boolean
  operation: string
  message: string
  reclaimed_bytes: number | null
  output: string
}

const ACTIONS: Action[] = [
  { id: 'homebrew', label: 'CLEAN HOMEBREW',  endpoint: '/api/cleanup/homebrew' },
  { id: 'docker',   label: 'CLEAN DOCKER',    endpoint: '/api/cleanup/docker',   dangerous: true },
  { id: 'pip',      label: 'PURGE PIP CACHE', endpoint: '/api/cleanup/pip' },
  { id: 'uv',       label: 'CLEAN UV CACHE',  endpoint: '/api/cleanup/uv' },
  { id: 'npm',      label: 'CLEAN NPM CACHE', endpoint: '/api/cleanup/npm' },
  { id: 'trash',    label: 'EMPTY TRASH',     endpoint: '/api/cleanup/trash',    dangerous: true },
]

function fmtBytes(b: number | null): string {
  if (!b) return ''
  if (b >= 1_073_741_824) return `${(b / 1_073_741_824).toFixed(2)} GB`
  if (b >= 1_048_576)     return `${(b / 1_048_576).toFixed(1)} MB`
  if (b >= 1_024)         return `${(b / 1_024).toFixed(0)} KB`
  return `${b} B`
}

export default function CleanupPanel() {
  const [loading,  setLoading]  = useState<string | null>(null)
  const [confirm,  setConfirm]  = useState<Action | null>(null)
  const [results,  setResults]  = useState<Result[]>([])

  const run = async (action: Action) => {
    if (action.dangerous && confirm?.id !== action.id) {
      setConfirm(action)
      return
    }
    setConfirm(null)
    setLoading(action.id)
    try {
      const res  = await fetch(action.endpoint, { method: 'POST' })
      const data = (await res.json()) as Result
      setResults((prev) => [data, ...prev].slice(0, 30))
    } catch (err) {
      setResults((prev) => [{
        success: false, operation: action.label,
        message: 'Request failed', reclaimed_bytes: null, output: String(err),
      }, ...prev].slice(0, 30))
    } finally {
      setLoading(null)
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <div className="forge-card space-y-1.5">
        <div className="forge-label mb-4">ACTIONS</div>
        {ACTIONS.map((action) => (
          <div key={action.id}>
            {confirm?.id === action.id && (
              <div className="mb-1.5 text-[10px] tracking-widest border border-forge-amber/40 rounded-sm px-3 py-2 flex items-center justify-between text-forge-amber">
                <span>CONFIRM DESTRUCTIVE ACTION?</span>
                <div className="flex gap-2">
                  <button className="forge-btn-danger" onClick={() => run(action)}>CONFIRM</button>
                  <button className="forge-btn" onClick={() => setConfirm(null)}>CANCEL</button>
                </div>
              </div>
            )}
            <button
              className={`w-full text-left flex items-center justify-between forge-btn ${action.dangerous ? 'hover:border-forge-red hover:text-forge-red' : ''}`}
              disabled={loading === action.id}
              onClick={() => run(action)}
            >
              <span>{action.label}</span>
              {loading === action.id && <span className="text-forge-dim animate-pulse">RUNNING...</span>}
            </button>
          </div>
        ))}
      </div>

      <div className="forge-card">
        <div className="forge-label mb-4">OPERATION LOG</div>
        <div className="space-y-2 max-h-96 overflow-auto">
          {results.length === 0 && (
            <div className="text-forge-dim text-[10px] tracking-widest text-center py-10">NO OPERATIONS YET</div>
          )}
          <AnimatePresence initial={false}>
            {results.map((r, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: -6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className={`text-[11px] border rounded-sm p-3 ${r.success ? 'border-forge-border' : 'border-forge-red/30'}`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="tracking-widest text-forge-text">{r.operation}</span>
                  <span className={r.success ? 'text-forge-green' : 'text-forge-red'}>{r.success ? '✓' : '✗'}</span>
                </div>
                <div className="text-forge-dim">{r.message}</div>
                {r.reclaimed_bytes !== null && r.reclaimed_bytes > 0 && (
                  <div className="text-forge-green mt-1 text-[10px]">↓ {fmtBytes(r.reclaimed_bytes)} reclaimed</div>
                )}
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      </div>
    </div>
  )
}
