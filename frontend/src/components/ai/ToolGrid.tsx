import type { ToolName, ToolStatus } from '@/types/ai'

const AVAILABILITY_STYLE: Record<string, string> = {
  available:   'text-baby-green border-baby-green/30',
  degraded:    'text-baby-amber border-baby-amber/30',
  unavailable: 'text-baby-dim/40 border-baby-border/20',
}

const DOT_STYLE: Record<string, string> = {
  available:   'bg-baby-green',
  degraded:    'bg-baby-amber',
  unavailable: 'bg-baby-muted',
}

interface Props {
  tools: ToolStatus[]
  loading: boolean
  selectedTools: ToolName[]
  onToggle: (name: ToolName) => void
}

export default function ToolGrid({ tools, loading, selectedTools, onToggle }: Props) {
  if (loading) {
    return (
      <div className="text-[9px] text-baby-dim tracking-widest animate-pulse">
        PROBING TOOLS...
      </div>
    )
  }

  return (
    <div className="flex flex-wrap gap-1.5">
      {tools.map((t) => {
        const active  = selectedTools.includes(t.name as ToolName)
        const avail   = t.availability
        const canSelect = avail !== 'unavailable'
        return (
          <button
            key={t.name}
            disabled={!canSelect}
            onClick={() => canSelect && onToggle(t.name as ToolName)}
            title={t.reason ?? t.description}
            className={[
              'flex items-center gap-1.5 px-2.5 py-1 rounded-sm border text-[9px] tracking-widest',
              'transition-all duration-100',
              active && canSelect
                ? 'bg-baby-muted border-baby-border text-baby-text cursor-pointer'
                : canSelect
                ? `${AVAILABILITY_STYLE[avail]} opacity-60 hover:opacity-90 cursor-pointer`
                : 'border-baby-border/20 text-baby-dim/30 cursor-not-allowed',
            ].join(' ')}
          >
            <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${DOT_STYLE[avail]}`} />
            {t.name.toUpperCase()}
          </button>
        )
      })}
    </div>
  )
}
