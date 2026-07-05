import { useEffect, useState } from 'react'
import { api } from '@/lib/api'
import SectionWrapper from './SectionWrapper'

interface Capability {
  name: string
  status: 'available' | 'degraded' | 'unavailable'
  reason: string | null
}

const STATUS_COLOR: Record<Capability['status'], string> = {
  available:   'text-baby-green',
  degraded:    'text-baby-amber',
  unavailable: 'text-baby-dim',
}

const STATUS_DOT: Record<Capability['status'], string> = {
  available:   'bg-baby-green',
  degraded:    'bg-baby-amber',
  unavailable: 'bg-baby-muted',
}

interface PinProps { isPinned?: boolean; onPin?: () => void }

export default function DiagnosticsSection({ isPinned, onPin }: PinProps = {}) {
  const [caps, setCaps]     = useState<Capability[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError]   = useState<string | null>(null)

  useEffect(() => {
    api.get<Capability[]>('/api/diagnostics/capabilities')
      .then((data) => { setCaps(data); setError(null) })
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false))
  }, [])

  const unavailable = caps.filter((c) => c.status === 'unavailable')
  const degraded    = caps.filter((c) => c.status === 'degraded')
  const available   = caps.filter((c) => c.status === 'available')

  const sectionStatus =
    error ? 'unavailable' :
    degraded.length > 0 || unavailable.length > 0 ? 'degraded' :
    'available'

  return (
    <SectionWrapper id="diagnostics" title="Diagnostics" status={sectionStatus as any} delay={0.3} isPinned={isPinned} onPin={onPin}>
      {loading && (
        <div className="baby-card text-baby-dim text-[10px] tracking-widest animate-pulse">
          LOADING...
        </div>
      )}

      {!loading && error && (
        <div className="baby-card space-y-1">
          <div className="text-[10px] text-baby-red">Backend unreachable</div>
          <div className="text-[9px] text-baby-dim">{error}</div>
          <div className="text-[9px] text-baby-dim/60 mt-1">Run <code className="text-baby-amber">./scripts/dev.sh</code> to start the backend.</div>
        </div>
      )}

      {!loading && !error && (
        <div className="baby-card">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-x-6 gap-y-2">
            {[...available, ...degraded, ...unavailable].map((cap) => (
              <div key={cap.name} className="flex items-start gap-2 py-1.5">
                <span className={`w-1.5 h-1.5 rounded-full mt-0.5 shrink-0 ${STATUS_DOT[cap.status]}`} />
                <div className="min-w-0">
                  <span className={`text-[11px] uppercase tracking-widest ${STATUS_COLOR[cap.status]}`}>
                    {cap.name}
                  </span>
                  {cap.reason && (
                    <div className="text-[9px] text-baby-dim leading-snug mt-0.5 opacity-70">
                      {cap.reason}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </SectionWrapper>
  )
}
