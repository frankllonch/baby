import type { TimeWindow } from '@/types/telemetry'

const WINDOWS: { key: TimeWindow; label: string }[] = [
  { key: '1h',    label: '1H'    },
  { key: 'today', label: 'TODAY' },
  { key: '7d',    label: '7D'    },
  { key: '30d',   label: '30D'   },
]

interface Props {
  value: TimeWindow
  onChange: (w: TimeWindow) => void
}

export default function TimeRangeControl({ value, onChange }: Props) {
  return (
    <div className="flex items-center gap-0.5">
      {WINDOWS.map(({ key, label }) => (
        <button
          key={key}
          onClick={() => onChange(key)}
          className={[
            'px-2.5 py-1 text-[9px] tracking-widest rounded-sm transition-colors duration-100 cursor-pointer',
            value === key
              ? 'bg-baby-muted text-baby-text border border-baby-border'
              : 'text-baby-dim hover:text-baby-text border border-transparent hover:border-baby-border/50',
          ].join(' ')}
        >
          {label}
        </button>
      ))}
    </div>
  )
}
