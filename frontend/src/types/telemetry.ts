export type TimeWindow = '1h' | 'today' | '7d' | '30d'

export type SeriesKey =
  | 'cpu'
  | 'mem'
  | 'swap'
  | 'disk'
  | 'disk_read'
  | 'disk_write'
  | 'net_recv'
  | 'net_sent'
  | 'battery'

export interface TimePoint {
  ts: number        // Unix timestamp (seconds)
  v: number | null  // null when no data for the bucket
}

export interface TelemetryRange {
  window: TimeWindow
  from_ts: number
  to_ts: number
  step_seconds: number
  series: Partial<Record<SeriesKey, TimePoint[]>>
}

export interface TelemetryStatus {
  rows: number
  oldest_ts: number | null
  newest_ts: number | null
  db_size_bytes: number
  retention_days: number
  telemetry_interval: number
}

export interface SeriesMeta {
  label: string
  color: string
  unit: string
  isRate: boolean  // bytes/sec series need different Y axis handling
}

export const SERIES_META: Record<SeriesKey, SeriesMeta> = {
  cpu:        { label: 'CPU',      color: '#d8d8d8', unit: '%',   isRate: false },
  mem:        { label: 'RAM',      color: '#3b82f6', unit: '%',   isRate: false },
  swap:       { label: 'SWAP',     color: '#9333ea', unit: '%',   isRate: false },
  disk:       { label: 'DISK',     color: '#f59e0b', unit: '%',   isRate: false },
  disk_read:  { label: 'DISK R',   color: '#22c55e', unit: 'B/s', isRate: true  },
  disk_write: { label: 'DISK W',   color: '#a3a3a3', unit: 'B/s', isRate: true  },
  net_recv:   { label: 'NET ↓',   color: '#06b6d4', unit: 'B/s', isRate: true  },
  net_sent:   { label: 'NET ↑',   color: '#555555', unit: 'B/s', isRate: true  },
  battery:    { label: 'BATTERY', color: '#10b981', unit: '%',   isRate: false },
}
