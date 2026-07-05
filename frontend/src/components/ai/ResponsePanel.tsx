import { motion } from 'framer-motion'
import type { ChatResponse } from '@/types/ai'

function fmtMs(ms: number): string {
  return ms < 1000 ? `${ms}ms` : `${(ms / 1000).toFixed(1)}s`
}

interface Props {
  response: ChatResponse | null
  error: string | null
  onReset: () => void
}

export default function ResponsePanel({ response, error, onReset }: Props) {
  if (!response && !error) return null

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="space-y-2"
    >
      {error && (
        <div className="border border-baby-red/30 rounded-sm p-3">
          <div className="text-[9px] tracking-widest text-baby-red uppercase mb-1">Error</div>
          <div className="text-[10px] text-baby-red/80">{error}</div>
        </div>
      )}

      {response && (
        <div className="border border-baby-border rounded-sm">
          {/* Header */}
          <div className="flex items-center gap-2 px-3 py-1.5 border-b border-baby-border/30">
            <span className="text-[9px] tracking-widest text-baby-dim uppercase">
              {response.provider} / {response.model}
            </span>
            <span className="text-[8px] text-baby-dim/40 ml-auto">
              {fmtMs(response.duration_ms)}
            </span>
          </div>
          {/* Response body */}
          <div className="px-3 py-3">
            <pre className="text-[11px] text-baby-text whitespace-pre-wrap font-sans leading-relaxed">
              {response.response}
            </pre>
          </div>
        </div>
      )}

      {/* Reset */}
      <div className="flex justify-end">
        <button onClick={onReset} className="baby-btn">
          CLEAR
        </button>
      </div>
    </motion.div>
  )
}
