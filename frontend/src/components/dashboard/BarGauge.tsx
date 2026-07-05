import { motion } from 'framer-motion'

interface Props {
  label: string
  value: number        // 0–100
  detail?: string      // e.g. "7.1 GB / 16.0 GB"
  accent?: 'default' | 'amber' | 'red'
}

const FILL: Record<string, string> = {
  default: '#ffffff',
  amber: '#f59e0b',
  red: '#ef4444',
}

type Accent = NonNullable<Props['accent']>

function accentFor(value: number, explicitAccent?: Props['accent']): Accent {
  if (explicitAccent && explicitAccent !== 'default') return explicitAccent
  if (value > 90) return 'red'
  if (value > 75) return 'amber'
  return 'default'
}

export default function BarGauge({ label, value, detail, accent }: Props) {
  const resolved: Accent = accentFor(value, accent)
  const fill = FILL[resolved]
  const pct = Math.min(100, Math.max(0, value))

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between">
        <span className="text-[9px] text-baby-dim tracking-widest uppercase">{label}</span>
        <span className="text-[10px] text-baby-text tabular-nums">
          {pct.toFixed(1)}%
          {detail && <span className="text-baby-dim ml-2">{detail}</span>}
        </span>
      </div>
      <div className="h-[3px] bg-baby-muted rounded-full overflow-hidden">
        <motion.div
          className="h-full rounded-full"
          initial={false}
          animate={{ width: `${pct}%`, backgroundColor: fill }}
          transition={{ duration: 0.35, ease: 'linear' }}
        />
      </div>
    </div>
  )
}
