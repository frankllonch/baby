import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'

interface Penalty { reason: string; penalty: number }
interface HealthData { score: number; grade: string; penalties: Penalty[] }

const GRADE_COLOR: Record<string, string> = {
  A: 'text-baby-green',
  B: 'text-baby-green',
  C: 'text-baby-amber',
  D: 'text-baby-amber',
  F: 'text-baby-red',
}

const SCORE_BG: Record<string, string> = {
  A: 'bg-baby-green',
  B: 'bg-baby-green',
  C: 'bg-baby-amber',
  D: 'bg-baby-amber',
  F: 'bg-baby-red',
}

export default function HealthPanel() {
  const [data,    setData]    = useState<HealthData | null>(null)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/health/score')
      setData(await res.json())
    } catch {}
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  if (loading || !data) {
    return (
      <div className="baby-card text-baby-dim text-[10px] tracking-widest text-center py-16 animate-pulse">
        COMPUTING HEALTH SCORE...
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="baby-card flex items-center gap-10">
        <div>
          <div className="baby-label mb-2">GRADE</div>
          <div className={`text-7xl font-normal leading-none ${GRADE_COLOR[data.grade] ?? 'text-baby-text'}`}>
            {data.grade}
          </div>
        </div>
        <div>
          <div className="baby-label mb-2">SCORE</div>
          <div className="text-5xl font-normal text-baby-text">
            {data.score}<span className="text-xl text-baby-dim ml-1">/100</span>
          </div>
        </div>
        <div className="flex-1">
          <div className="baby-label mb-2">HEALTH</div>
          <div className="h-1.5 bg-baby-muted rounded-full overflow-hidden">
            <motion.div
              className={`h-full rounded-full ${SCORE_BG[data.grade] ?? 'bg-baby-text'}`}
              initial={{ width: 0 }}
              animate={{ width: `${data.score}%` }}
              transition={{ duration: 1, ease: 'easeOut' }}
            />
          </div>
        </div>
        <button className="baby-btn" onClick={load}>REFRESH</button>
      </div>

      <div className="baby-card">
        <div className="baby-label mb-4">PENALTIES</div>
        {data.penalties.length === 0 ? (
          <div className="text-baby-green text-[10px] tracking-widest">ALL SYSTEMS OPTIMAL</div>
        ) : (
          <div className="space-y-0.5">
            {data.penalties.map((p, i) => (
              <div key={i} className="text-[11px] flex items-center justify-between border-b border-baby-border/30 py-2">
                <span className="text-baby-text">{p.reason}</span>
                <span className="text-baby-red">−{p.penalty} pts</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
