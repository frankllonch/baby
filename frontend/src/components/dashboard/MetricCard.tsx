import { ReactNode } from 'react'

interface Props {
  label: string
  value: string
  subvalue?: string
  accent?: 'default' | 'green' | 'amber' | 'red'
  children?: ReactNode
}

const ACCENT: Record<string, string> = {
  default: 'text-baby-text',
  green: 'text-baby-green',
  amber: 'text-baby-amber',
  red: 'text-baby-red',
}

export default function MetricCard({ label, value, subvalue, accent = 'default', children }: Props) {
  return (
    <div className="baby-card flex flex-col gap-2 min-w-0">
      <div className="baby-label">{label}</div>
      <div className={`text-2xl font-normal tracking-tight ${ACCENT[accent]}`}>{value}</div>
      {subvalue && <div className="text-[10px] text-baby-dim">{subvalue}</div>}
      {children && <div className="mt-1">{children}</div>}
    </div>
  )
}
