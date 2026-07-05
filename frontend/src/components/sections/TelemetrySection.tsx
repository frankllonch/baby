import { useState } from 'react'
import SectionWrapper from './SectionWrapper'
import FetchErrorCard from '@/components/ui/FetchErrorCard'
import TimeRangeControl from '@/components/telemetry/TimeRangeControl'
import SeriesToggle from '@/components/telemetry/SeriesToggle'
import TelemetryChart from '@/components/telemetry/TelemetryChart'
import { useTelemetry } from '@/hooks/useTelemetry'
import type { SeriesKey, TimeWindow } from '@/types/telemetry'

function fmtBytes(b: number): string {
  if (b >= 1_073_741_824) return `${(b / 1_073_741_824).toFixed(1)} GB`
  if (b >= 1_048_576)     return `${(b / 1_048_576).toFixed(1)} MB`
  if (b >= 1_024)         return `${(b / 1_024).toFixed(0)} KB`
  return `${b} B`
}

function fmtAge(ts: number | null): string {
  if (ts == null) return '—'
  const ago = Math.floor((Date.now() / 1000) - ts)
  if (ago < 60)   return `${ago}s ago`
  if (ago < 3600) return `${Math.floor(ago / 60)}m ago`
  if (ago < 86400) return `${Math.floor(ago / 3600)}h ago`
  return `${Math.floor(ago / 86400)}d ago`
}

const DEFAULT_SERIES: SeriesKey[] = ['cpu', 'mem']
const DEFAULT_WINDOW: TimeWindow  = '1h'

interface PinProps { isPinned?: boolean; onPin?: () => void }

export default function TelemetrySection({ isPinned, onPin }: PinProps = {}) {
  const [window, setWindow]   = useState<TimeWindow>(DEFAULT_WINDOW)
  const [series, setSeries]   = useState<SeriesKey[]>(DEFAULT_SERIES)

  const { data, status, loading, error } = useTelemetry(window, series)

  const totalPoints = data
    ? Object.values(data.series).reduce((s, pts) => s + (pts?.length ?? 0), 0)
    : 0

  return (
    <SectionWrapper id="history" title="History" delay={0.4} isPinned={isPinned} onPin={onPin}>

      {error && (
        <FetchErrorCard error={error} hint="Historical telemetry requires the baby backend to be running." />
      )}

      {!error && (
        <div className="baby-card space-y-4">

          {/* ── Controls row ──────────────────────────────────────────── */}
          <div className="flex items-center justify-between gap-4 flex-wrap">
            <TimeRangeControl value={window} onChange={setWindow} />
            <div className="flex-1 min-w-0">
              <SeriesToggle active={series} onChange={setSeries} />
            </div>
          </div>

          {/* ── Main chart ─────────────────────────────────────────────── */}
          <TelemetryChart
            range={data}
            activeSeries={series}
            loading={loading}
            height={260}
          />

          {/* ── Status footer ──────────────────────────────────────────── */}
          {status && (
            <div className="flex items-center gap-4 pt-1 border-t border-baby-border/30 text-[9px] text-baby-dim flex-wrap">
              <span>
                {status.rows.toLocaleString()} samples stored
              </span>
              <span>oldest: {fmtAge(status.oldest_ts)}</span>
              <span>db: {fmtBytes(status.db_size_bytes)}</span>
              <span>interval: {status.telemetry_interval}s</span>
              <span>retention: {status.retention_days}d</span>
              {loading && (
                <span className="ml-auto animate-pulse">UPDATING...</span>
              )}
            </div>
          )}

        </div>
      )}

    </SectionWrapper>
  )
}
