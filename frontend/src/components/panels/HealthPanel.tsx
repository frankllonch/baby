import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'

interface Penalty { reason: string; penalty: number }
interface HealthData { score: number; grade: string; penalties: Penalty[] }

const GRADE_COLOR: Record<string, string> = {
  A: 'text-forge-green',
  B: 'text-forge-green',
  C: 'text-forge-amber',
  D: 'text-forge-amber',
  F: 'text-forge-red',
}

const SCORE_BG: Record<string, string> = {
  A: 'bg-forge-green',
  B: 'bg-forge-green',
  C: 'bg-forge-amber',
  D: 'bg-forge-amber',
  F: 'bg-forge-red',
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
      <div className="forge-card text-forge-dim text-[10px] tracking-widest text-center py-16 animate-pulse">
        COMPUTING HEALTH SCORE...
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="forge-card flex items-center gap-10">
        <div>
          <div className="forge-label mb-2">GRADE</div>
          <div className={`text-7xl font-light leading-none ${GRADE_COLOR[data.grade] ?? 'text-forge-text'}`}>
            {data.grade}
          </div>
        </div>
        <div>
          <div className="forge-label mb-2">SCORE</div>
          <div className="text-5xl font-light text-forge-text">
            {data.score}<span className="text-xl text-forge-dim ml-1">/100</span>
          </div>
        </div>
        <div className="flex-1">
          <div className="forge-label mb-2">HEALTH</div>
          <div className="h-1.5 bg-forge-muted rounded-full overflow-hidden">
            <motion.div
              className={`h-full rounded-full ${SCORE_BG[data.grade] ?? 'bg-forge-text'}`}
              initial={{ width: 0 }}
              animate={{ width: `${data.score}%` }}
              transition={{ duration: 1, ease: 'easeOut' }}
            />
          </div>
        </div>
        <button className="forge-btn" onClick={load}>REFRESH</button>
      </div>

      <div className="forge-card">
        <div className="forge-label mb-4">PENALTIES</div>
        {data.penalties.length === 0 ? (
          <div className="text-forge-green text-[10px] tracking-widest">ALL SYSTEMS OPTIMAL</div>
        ) : (
          <div className="space-y-0.5">
            {data.penalties.map((p, i) => (
              <div key={i} className="text-[11px] flex items-center justify-between border-b border-forge-border/30 py-2">
                <span className="text-forge-text">{p.reason}</span>
                <span className="text-forge-red">−{p.penalty} pts</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
