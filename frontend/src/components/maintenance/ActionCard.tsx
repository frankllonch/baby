import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import type { ActionPreview, ExecutionResult, MaintenanceCapability } from '@/types/maintenance'
import { fetchPreview, executeAction } from '@/hooks/useMaintenance'

function fmtBytes(b: number | null): string {
  if (b == null || b === 0) return ''
  if (b >= 1_073_741_824) return `${(b / 1_073_741_824).toFixed(2)} GB`
  if (b >= 1_048_576)     return `${(b / 1_048_576).toFixed(1)} MB`
  if (b >= 1_024)         return `${(b / 1_024).toFixed(0)} KB`
  return `${b} B`
}

type Phase = 'idle' | 'loading_preview' | 'preview' | 'executing' | 'result' | 'error'

interface Props {
  capability: MaintenanceCapability
  onExecuted: () => void
}

const STATUS_DOT: Record<string, string> = {
  available:   'bg-baby-green',
  degraded:    'bg-baby-amber',
  unavailable: 'bg-baby-muted',
}

export default function ActionCard({ capability, onExecuted }: Props) {
  const [phase, setPhase]     = useState<Phase>('idle')
  const [preview, setPreview] = useState<ActionPreview | null>(null)
  const [result, setResult]   = useState<ExecutionResult | null>(null)
  const [errMsg, setErrMsg]   = useState<string | null>(null)

  const isUnavailable = capability.status === 'unavailable'

  const handlePreview = async () => {
    setPhase('loading_preview')
    try {
      const p = await fetchPreview(capability.action_id)
      setPreview(p)
      setPhase('preview')
    } catch (e) {
      setErrMsg(String(e))
      setPhase('error')
    }
  }

  const handleExecute = async () => {
    setPhase('executing')
    try {
      const r = await executeAction(capability.action_id)
      setResult(r)
      setPhase('result')
      onExecuted()
    } catch (e) {
      setErrMsg(String(e))
      setPhase('error')
    }
  }

  const reset = () => {
    setPhase('idle')
    setPreview(null)
    setResult(null)
    setErrMsg(null)
  }

  return (
    <div className="baby-card flex flex-col gap-3 min-h-[140px]">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${STATUS_DOT[capability.status]}`} />
          <span className="baby-label">{capability.label.toUpperCase()}</span>
        </div>
        <span className="text-[9px] text-baby-dim tracking-widest font-mono">
          {capability.tool}
        </span>
      </div>

      <AnimatePresence mode="wait" initial={false}>

        {/* ── idle ─────────────────────────────────────────────────────── */}
        {phase === 'idle' && (
          <motion.div key="idle"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            transition={{ duration: 0.15 }}
            className="flex flex-col gap-3 flex-1"
          >
            {capability.reason && (
              <p className="text-[10px] text-baby-dim leading-relaxed">{capability.reason}</p>
            )}
            {capability.is_destructive && !isUnavailable && (
              <p className="text-[9px] text-baby-amber/70 tracking-wide">DESTRUCTIVE ACTION</p>
            )}
            <div className="mt-auto">
              <button
                className="baby-btn w-full text-center"
                onClick={handlePreview}
                disabled={isUnavailable}
              >
                PREVIEW
              </button>
            </div>
          </motion.div>
        )}

        {/* ── loading_preview ────────────────────────────────────────────── */}
        {phase === 'loading_preview' && (
          <motion.div key="loading"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="flex-1 flex items-center justify-center"
          >
            <span className="text-[10px] text-baby-dim tracking-widest animate-pulse">
              LOADING PREVIEW...
            </span>
          </motion.div>
        )}

        {/* ── preview ────────────────────────────────────────────────────── */}
        {phase === 'preview' && preview && (
          <motion.div key="preview"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            transition={{ duration: 0.15 }}
            className="flex flex-col gap-2.5 text-[11px]"
          >
            {/* Command */}
            <div className="font-mono text-[10px] text-baby-dim bg-baby-muted/50 px-2 py-1 rounded-sm border border-baby-border/50">
              $ {preview.command_display}
            </div>

            {/* Details */}
            {preview.details.length > 0 && (
              <div className="max-h-28 overflow-auto space-y-0.5">
                {preview.details.map((line, i) => (
                  <div key={i} className="text-[10px] text-baby-dim leading-relaxed truncate">
                    {line}
                  </div>
                ))}
              </div>
            )}

            {/* Estimated space */}
            {preview.estimated_space_bytes != null && preview.estimated_space_bytes > 0 && (
              <div className="text-[10px] text-baby-text">
                Estimated: <span className="text-baby-green">{fmtBytes(preview.estimated_space_bytes)}</span>
              </div>
            )}

            {/* Warning */}
            {preview.warning && (
              <div className="text-[10px] text-baby-amber/80 border border-baby-amber/20 px-2 py-1.5 rounded-sm">
                {preview.warning}
              </div>
            )}

            {/* Actions */}
            <div className="flex gap-2 pt-1">
              <button className="baby-btn flex-1 text-center" onClick={reset}>
                CANCEL
              </button>
              <button
                className={`flex-1 text-center ${capability.is_destructive ? 'baby-btn-danger' : 'baby-btn'}`}
                onClick={handleExecute}
              >
                {capability.is_destructive ? 'CONFIRM & RUN' : 'RUN'}
              </button>
            </div>
          </motion.div>
        )}

        {/* ── executing ──────────────────────────────────────────────────── */}
        {phase === 'executing' && (
          <motion.div key="executing"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="flex-1 flex items-center justify-center"
          >
            <span className="text-[10px] text-baby-dim tracking-widest animate-pulse">
              RUNNING...
            </span>
          </motion.div>
        )}

        {/* ── result ─────────────────────────────────────────────────────── */}
        {phase === 'result' && result && (
          <motion.div key="result"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            transition={{ duration: 0.15 }}
            className="flex flex-col gap-2"
          >
            {/* Status line */}
            <div className="flex items-center justify-between">
              <span className={`text-[11px] ${result.success ? 'text-baby-green' : 'text-baby-red'}`}>
                {result.success ? '✓ SUCCESS' : '✗ FAILED'}
              </span>
              <span className="text-[9px] text-baby-dim tabular-nums">
                {result.duration_seconds.toFixed(1)}s
              </span>
            </div>

            {/* Space metrics */}
            {result.metrics.recovered_bytes != null && result.metrics.recovered_bytes > 0 && (
              <div className="text-[10px] border border-baby-green/20 px-2 py-1.5 rounded-sm">
                <span className="text-baby-dim tracking-widest">RECOVERED </span>
                <span className="text-baby-green">{fmtBytes(result.metrics.recovered_bytes)}</span>
              </div>
            )}
            {result.metrics.before_bytes != null && (
              <div className="grid grid-cols-2 gap-2 text-[9px] text-baby-dim">
                <div>BEFORE <span className="text-baby-text">{fmtBytes(result.metrics.before_bytes)}</span></div>
                <div>AFTER  <span className="text-baby-text">{fmtBytes(result.metrics.after_bytes)}</span></div>
              </div>
            )}

            {/* Output log */}
            {result.output && (
              <pre className="text-[9px] text-baby-dim bg-baby-muted/30 px-2 py-1.5 rounded-sm max-h-24 overflow-auto leading-relaxed whitespace-pre-wrap border border-baby-border/30">
                {result.output}
              </pre>
            )}

            <button className="baby-btn w-full text-center mt-1" onClick={reset}>
              RESET
            </button>
          </motion.div>
        )}

        {/* ── error ──────────────────────────────────────────────────────── */}
        {phase === 'error' && (
          <motion.div key="error"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="flex flex-col gap-2 flex-1"
          >
            <div className="text-[10px] text-baby-red border border-baby-red/20 px-2 py-1.5 rounded-sm">
              {errMsg ?? 'Unknown error'}
            </div>
            <button className="baby-btn w-full text-center" onClick={reset}>
              RESET
            </button>
          </motion.div>
        )}

      </AnimatePresence>
    </div>
  )
}
