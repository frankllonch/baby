import type { SeriesKey } from '@/types/telemetry'
import { SERIES_META } from '@/types/telemetry'

const ALL_SERIES: SeriesKey[] = [
  'cpu', 'mem', 'disk', 'battery',      // percentage group
  'net_recv', 'net_sent',               // rate group
  'disk_read', 'disk_write', 'swap',
]

interface Props {
  active: SeriesKey[]
  onChange: (series: SeriesKey[]) => void
}

export default function SeriesToggle({ active, onChange }: Props) {
  const toggle = (key: SeriesKey) => {
    if (active.includes(key)) {
      if (active.length <= 1) return  // keep at least one series
      onChange(active.filter((k) => k !== key))
    } else {
      onChange([...active, key])
    }
  }

  return (
    <div className="flex items-center gap-1 flex-wrap">
      {ALL_SERIES.map((key) => {
        const meta = SERIES_META[key]
        const isActive = active.includes(key)
        return (
          <button
            key={key}
            onClick={() => toggle(key)}
            className={[
              'flex items-center gap-1.5 px-2 py-0.5 text-[9px] tracking-widest rounded-sm',
              'border transition-all duration-100 cursor-pointer',
              isActive
                ? 'border-baby-border text-baby-text'
                : 'border-transparent text-baby-dim/50 hover:text-baby-dim hover:border-baby-border/30',
            ].join(' ')}
          >
            <span
              className="w-1.5 h-1.5 rounded-full shrink-0"
              style={{ background: isActive ? meta.color : '#333' }}
            />
            {meta.label}
          </button>
        )
      })}
    </div>
  )
}
