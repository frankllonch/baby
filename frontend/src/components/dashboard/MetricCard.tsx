import { ReactNode } from 'react'

interface Props {
  label: string
  value: string
  subvalue?: string
  accent?: 'default' | 'green' | 'amber' | 'red'
  children?: ReactNode
}

const ACCENT: Record<string, string> = {
  default: 'text-forge-text',
  green: 'text-forge-green',
  amber: 'text-forge-amber',
  red: 'text-forge-red',
}

export default function MetricCard({ label, value, subvalue, accent = 'default', children }: Props) {
  return (
    <div className="forge-card flex flex-col gap-2 min-w-0">
      <div className="forge-label">{label}</div>
      <div className={`text-2xl font-light tracking-tight ${ACCENT[accent]}`}>{value}</div>
      {subvalue && <div className="text-[10px] text-forge-dim">{subvalue}</div>}
      {children && <div className="mt-1">{children}</div>}
    </div>
  )
}
