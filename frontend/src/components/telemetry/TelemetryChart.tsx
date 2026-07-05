import {
  ComposedChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import type { TelemetryRange, TimeWindow, SeriesKey, TimePoint } from '@/types/telemetry'
import { SERIES_META } from '@/types/telemetry'

// ── Formatters ────────────────────────────────────────────────────────────────

function fmtTs(ts: number, window: TimeWindow): string {
  const d = new Date(ts * 1000)
  if (window === '1h' || window === 'today') {
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  }
  if (window === '7d') {
    return d.toLocaleDateString([], { weekday: 'short', month: 'numeric', day: 'numeric' })
  }
  return d.toLocaleDateString([], { month: 'short', day: 'numeric' })
}

function fmtValue(v: number | null | undefined, unit: string): string {
  if (v == null) return '—'
  if (unit === 'B/s') {
    if (v >= 1_073_741_824) return `${(v / 1_073_741_824).toFixed(1)} GB/s`
    if (v >= 1_048_576)     return `${(v / 1_048_576).toFixed(1)} MB/s`
    if (v >= 1_024)         return `${(v / 1_024).toFixed(0)} KB/s`
    return `${v.toFixed(0)} B/s`
  }
  return `${v.toFixed(1)}${unit}`
}

// ── Merge series into recharts row format ─────────────────────────────────────

interface ChartRow {
  ts: number
  [key: string]: number | null
}

function buildChartData(
  series: Partial<Record<SeriesKey, TimePoint[]>>,
  activeSeries: SeriesKey[],
): ChartRow[] {
  const tsMap = new Map<number, ChartRow>()
  for (const key of activeSeries) {
    for (const pt of series[key] ?? []) {
      if (!tsMap.has(pt.ts)) tsMap.set(pt.ts, { ts: pt.ts })
      const row = tsMap.get(pt.ts)!
      row[key] = pt.v
    }
  }
  return Array.from(tsMap.values()).sort((a, b) => a.ts - b.ts)
}

// ── Tooltip ───────────────────────────────────────────────────────────────────

interface TooltipProps {
  active?: boolean
  payload?: Array<{ dataKey: string; value: number | null; color: string }>
  label?: number
  window: TimeWindow
}

function CustomTooltip({ active, payload, label, window }: TooltipProps) {
  if (!active || !payload?.length || label == null) return null
  const entries = payload.filter((p) => p.value != null)
  if (!entries.length) return null

  return (
    <div className="bg-baby-surface border border-baby-border rounded-sm px-3 py-2 text-[10px] shadow-lg">
      <div className="text-baby-dim mb-1.5 tabular-nums">{fmtTs(label, window)}</div>
      {entries.map((p) => {
        const meta = SERIES_META[p.dataKey as SeriesKey]
        if (!meta) return null
        return (
          <div key={p.dataKey} className="flex items-center gap-2 py-0.5">
            <span className="w-1.5 h-1.5 rounded-full shrink-0" style={{ background: p.color }} />
            <span className="text-baby-dim w-14 shrink-0">{meta.label}</span>
            <span className="text-baby-text tabular-nums ml-auto">
              {fmtValue(p.value, meta.unit)}
            </span>
          </div>
        )
      })}
    </div>
  )
}

// ── Empty / loading states ────────────────────────────────────────────────────

function ChartPlaceholder({ message }: { message: string }) {
  return (
    <div className="flex items-center justify-center h-full">
      <span className="text-[10px] text-baby-dim tracking-widest">{message}</span>
    </div>
  )
}

// ── Main chart ────────────────────────────────────────────────────────────────

interface Props {
  range: TelemetryRange | null
  activeSeries: SeriesKey[]
  loading: boolean
  height?: number
}

export default function TelemetryChart({
  range,
  activeSeries,
  loading,
  height = 240,
}: Props) {
  if (loading && !range) {
    return (
      <div style={{ height }}>
        <ChartPlaceholder message="LOADING HISTORY..." />
      </div>
    )
  }

  const chartData = range
    ? buildChartData(range.series, activeSeries)
    : []

  if (chartData.length === 0) {
    return (
      <div style={{ height }}>
        <ChartPlaceholder message="NO DATA YET — COLLECTING..." />
      </div>
    )
  }

  // Separate percentage and rate series for Y axis assignment
  const pctSeries  = activeSeries.filter((s) => !SERIES_META[s].isRate)
  const rateSeries = activeSeries.filter((s) => SERIES_META[s].isRate)
  const hasRate    = rateSeries.length > 0

  // Tick formatter for the X axis — sparse to avoid collision
  const totalPoints = chartData.length
  const xTickCount  = Math.min(6, totalPoints)

  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart
        data={chartData}
        margin={{ top: 4, right: hasRate ? 56 : 4, bottom: 0, left: -8 }}
      >
        <CartesianGrid
          strokeDasharray="2 4"
          stroke="#1c1c1c"
          vertical={false}
        />

        <XAxis
          dataKey="ts"
          type="number"
          domain={['dataMin', 'dataMax']}
          scale="time"
          tickCount={xTickCount}
          tickFormatter={(ts) => fmtTs(ts as number, range?.window ?? '1h')}
          tick={{ fontSize: 9, fill: '#555', fontFamily: 'Inter, sans-serif' }}
          axisLine={{ stroke: '#1c1c1c' }}
          tickLine={false}
        />

        {/* Left Y axis: percentages 0–100 */}
        <YAxis
          yAxisId="pct"
          domain={[0, 100]}
          width={32}
          tick={{ fontSize: 9, fill: '#555', fontFamily: 'Inter, sans-serif' }}
          tickFormatter={(v) => `${v}%`}
          axisLine={false}
          tickLine={false}
          tickCount={5}
        />

        {/* Right Y axis: byte rates (only when rate series active) */}
        {hasRate && (
          <YAxis
            yAxisId="rate"
            orientation="right"
            width={52}
            tick={{ fontSize: 9, fill: '#555', fontFamily: 'Inter, sans-serif' }}
            tickFormatter={(v) => fmtValue(v as number, 'B/s')}
            axisLine={false}
            tickLine={false}
            tickCount={4}
          />
        )}

        <Tooltip
          content={(props) => (
            <CustomTooltip
              {...(props as any)}
              window={range?.window ?? '1h'}
            />
          )}
          isAnimationActive={false}
          cursor={{ stroke: '#333', strokeWidth: 1 }}
        />

        {pctSeries.map((key) => (
          <Line
            key={key}
            yAxisId="pct"
            type="monotone"
            dataKey={key}
            stroke={SERIES_META[key].color}
            strokeWidth={1.5}
            dot={false}
            isAnimationActive={false}
            connectNulls={false}
          />
        ))}

        {rateSeries.map((key) => (
          <Line
            key={key}
            yAxisId="rate"
            type="monotone"
            dataKey={key}
            stroke={SERIES_META[key].color}
            strokeWidth={1.5}
            dot={false}
            isAnimationActive={false}
            connectNulls={false}
          />
        ))}
      </ComposedChart>
    </ResponsiveContainer>
  )
}
