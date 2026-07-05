import { useState } from 'react'
import { useMetricsStore } from '@/stores/metricsStore'
import type { ProcessInfo } from '@/types/metrics'

type Mode = 'cpu' | 'mem'

function fmtRuntime(s: number | null): string {
  if (s === null) return '—'
  if (s < 60)   return `${Math.floor(s)}s`
  if (s < 3600) return `${Math.floor(s / 60)}m`
  return `${Math.floor(s / 3600)}h`
}

function fmtMem(mb: number): string {
  return mb >= 1024 ? `${(mb / 1024).toFixed(1)}G` : `${mb.toFixed(0)}M`
}

function cpuColor(pct: number): string {
  if (pct > 80) return 'text-baby-red'
  if (pct > 40) return 'text-baby-amber'
  return 'text-baby-text'
}

function Row({ p, mode }: { p: ProcessInfo; mode: Mode }) {
  return (
    <tr className="border-b border-baby-border/30 hover:bg-baby-muted/20 transition-colors duration-75">
      <td className="py-1.5 pr-3 max-w-0">
        <div className="flex items-center gap-2 min-w-0">
          <span className="text-baby-dim w-4 shrink-0 text-center text-xs leading-none">
            {p.icon ?? '·'}
          </span>
          <span className="text-baby-text truncate">{p.name}</span>
        </div>
      </td>
      <td className={`text-right py-1.5 pr-3 tabular-nums ${cpuColor(p.cpu_percent)}`}>
        {p.cpu_percent.toFixed(1)}%
      </td>
      <td className="text-right py-1.5 pr-3 text-baby-text tabular-nums">
        {fmtMem(p.memory_mb)}
      </td>
      <td className="text-right py-1.5 pr-3 text-baby-dim tabular-nums hidden lg:table-cell">
        {p.memory_percent.toFixed(1)}%
      </td>
      <td className="text-right py-1.5 pr-3 text-baby-dim tabular-nums hidden md:table-cell">
        {p.pid}
      </td>
      <td className="text-right py-1.5 text-baby-dim tabular-nums hidden md:table-cell">
        {fmtRuntime(p.runtime_seconds)}
      </td>
    </tr>
  )
}

export default function ProcessRanking() {
  const [mode, setMode] = useState<Mode>('cpu')
  const snapshot = useMetricsStore((s) => s.snapshot)

  if (!snapshot) return null

  const procs = mode === 'cpu' ? snapshot.processes : snapshot.processes_by_mem

  return (
    <div className="baby-card">
      <div className="flex items-center justify-between mb-3">
        <div className="baby-label">PROCESSES</div>
        <div className="flex gap-1">
          {(['cpu', 'mem'] as Mode[]).map((m) => (
            <button
              key={m}
              onClick={() => setMode(m)}
              className={[
                'text-[9px] tracking-widest px-2 py-0.5 border rounded-sm transition-colors duration-100',
                mode === m
                  ? 'border-baby-text text-baby-text'
                  : 'border-baby-border text-baby-dim hover:border-baby-dim hover:text-baby-text',
              ].join(' ')}
            >
              {m.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      <div className="overflow-auto max-h-64">
        <table className="w-full text-[11px] border-collapse">
          <thead>
            <tr className="text-baby-dim border-b border-baby-border">
              <th className="py-1 font-normal tracking-widest text-left pr-3">PROCESS</th>
              <th className="py-1 font-normal tracking-widest text-right pr-3">CPU</th>
              <th className="py-1 font-normal tracking-widest text-right pr-3">MEM</th>
              <th className="py-1 font-normal tracking-widest text-right pr-3 hidden lg:table-cell">MEM%</th>
              <th className="py-1 font-normal tracking-widest text-right pr-3 hidden md:table-cell">PID</th>
              <th className="py-1 font-normal tracking-widest text-right hidden md:table-cell">TIME</th>
            </tr>
          </thead>
          <tbody>
            {procs.map((p) => <Row key={p.pid} p={p} mode={mode} />)}
            {procs.length === 0 && (
              <tr>
                <td colSpan={6} className="text-center text-baby-dim py-8 tracking-widest text-[10px]">
                  AWAITING DATA...
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
