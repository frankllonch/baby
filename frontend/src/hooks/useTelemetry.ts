import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '@/lib/api'
import type { SeriesKey, TelemetryRange, TelemetryStatus, TimeWindow } from '@/types/telemetry'

const POLL_MS = 15_000  // refresh chart every 15 s

export interface TelemetryState {
  data: TelemetryRange | null
  status: TelemetryStatus | null
  loading: boolean
  error: string | null
  refresh: () => void
}

export function useTelemetry(
  window: TimeWindow,
  series: SeriesKey[],
): TelemetryState {
  const [data, setData]       = useState<TelemetryRange | null>(null)
  const [status, setStatus]   = useState<TelemetryStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState<string | null>(null)
  const cancelRef             = useRef(false)

  const load = useCallback(async () => {
    cancelRef.current = false
    try {
      const seriesParam = series.join(',')
      const [range, stat] = await Promise.all([
        api.get<TelemetryRange>(`/api/telemetry/range?window=${window}&series=${seriesParam}`),
        api.get<TelemetryStatus>('/api/telemetry/status'),
      ])
      if (!cancelRef.current) {
        setData(range)
        setStatus(stat)
        setError(null)
      }
    } catch (e) {
      if (!cancelRef.current) setError(String(e))
    } finally {
      if (!cancelRef.current) setLoading(false)
    }
  }, [window, series.join(',')])

  useEffect(() => {
    setLoading(true)
    load()
    const id = setInterval(load, POLL_MS)
    return () => {
      cancelRef.current = true
      clearInterval(id)
    }
  }, [load])

  return { data, status, loading, error, refresh: load }
}
