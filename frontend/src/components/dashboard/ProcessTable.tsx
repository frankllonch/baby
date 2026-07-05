import { useMetricsStore } from '@/stores/metricsStore'

function fmtRuntime(s: number | null): string {
  if (s === null) return '—'
  if (s < 60) return `${Math.floor(s)}s`
  if (s < 3600) return `${Math.floor(s / 60)}m`
  return `${Math.floor(s / 3600)}h`
}

function fmtMem(mb: number): string {
  return mb >= 1024 ? `${(mb / 1024).toFixed(1)}G` : `${mb.toFixed(0)}M`
}

export default function ProcessTable() {
  const processes = useMetricsStore((s) => s.snapshot?.processes ?? [])

  return (
    <div className="baby-card overflow-hidden">
      <div className="baby-label mb-3">TOP PROCESSES</div>
      <div className="overflow-auto max-h-72">
        <table className="w-full text-[11px] border-collapse">
          <thead>
            <tr className="text-baby-dim border-b border-baby-border">
              {['PROCESS', 'CPU', 'MEM', 'PID', 'TIME', 'USER'].map((h, i) => (
                <th key={h} className={`py-1 font-normal tracking-widest ${i === 0 ? 'text-left pr-3' : 'text-right pr-3'}`}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {processes.map((p) => (
              <tr key={p.pid} className="border-b border-baby-border/40 hover:bg-baby-muted/20 transition-colors">
                <td className="py-1.5 pr-3">
                  <span className="mr-2 text-sm">{p.icon ?? '·'}</span>
                  <span className="text-baby-text">{p.name}</span>
                </td>
                <td className={`text-right py-1.5 pr-3 ${p.cpu_percent > 80 ? 'text-baby-red' : p.cpu_percent > 50 ? 'text-baby-amber' : 'text-baby-text'}`}>
                  {p.cpu_percent.toFixed(1)}%
                </td>
                <td className="text-right py-1.5 pr-3 text-baby-text">{fmtMem(p.memory_mb)}</td>
                <td className="text-right py-1.5 pr-3 text-baby-dim">{p.pid}</td>
                <td className="text-right py-1.5 pr-3 text-baby-dim">{fmtRuntime(p.runtime_seconds)}</td>
                <td className="text-right py-1.5 text-baby-dim max-w-[72px] truncate">{p.username}</td>
              </tr>
            ))}
            {processes.length === 0 && (
              <tr>
                <td colSpan={6} className="text-center text-baby-dim py-10 tracking-widest">AWAITING DATA...</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
