import { motion, AnimatePresence } from 'framer-motion'
import type { ToolCallRecord } from '@/types/ai'

function fmtMs(ms: number): string {
  return ms < 1000 ? `${ms}ms` : `${(ms / 1000).toFixed(1)}s`
}

function TraceRow({ call, index }: { call: ToolCallRecord; index: number }) {
  return (
    <motion.div
      initial={{ opacity: 0, x: -4 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.2, delay: index * 0.05 }}
      className="flex items-start gap-2 py-1 border-b border-baby-border/20 last:border-0"
    >
      <span className={[
        'w-1.5 h-1.5 rounded-full mt-1 shrink-0',
        call.success ? 'bg-baby-green' : 'bg-baby-red',
      ].join(' ')} />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="text-[9px] tracking-widest text-baby-text uppercase">
            {call.tool}
          </span>
          <span className="text-[8px] text-baby-dim/50 ml-auto shrink-0">
            {fmtMs(call.duration_ms)}
          </span>
        </div>
        <div className="text-[9px] text-baby-dim truncate">{call.output_summary}</div>
        {call.error && (
          <div className="text-[9px] text-baby-red truncate">{call.error}</div>
        )}
      </div>
    </motion.div>
  )
}

interface Props {
  calls: ToolCallRecord[]
  running: boolean
}

export default function ActionTrace({ calls, running }: Props) {
  if (!running && calls.length === 0) return null

  return (
    <div className="border border-baby-border/30 rounded-sm">
      <div className="flex items-center gap-2 px-3 py-1.5 border-b border-baby-border/20">
        <span className="text-[9px] tracking-widest text-baby-dim uppercase">Tool Trace</span>
        {running && (
          <span className="text-[8px] text-baby-amber animate-pulse ml-auto">RUNNING...</span>
        )}
        {!running && calls.length > 0 && (
          <span className="text-[8px] text-baby-dim/50 ml-auto">
            {calls.filter(c => c.success).length}/{calls.length} ok
          </span>
        )}
      </div>
      <div className="px-3 py-1">
        <AnimatePresence>
          {calls.map((call, i) => (
            <TraceRow key={`${call.tool}-${i}`} call={call} index={i} />
          ))}
        </AnimatePresence>
        {running && calls.length === 0 && (
          <div className="py-2 text-[9px] text-baby-dim/40 animate-pulse">
            gathering context...
          </div>
        )}
      </div>
    </div>
  )
}
