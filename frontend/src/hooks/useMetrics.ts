import { useMetricsStore } from '@/stores/metricsStore'
import { useWebSocket } from '@/hooks/useWebSocket'
import type { MetricsSnapshot } from '@/types/metrics'

const WS_URL = 'ws://localhost:8000/api/metrics/ws'

export function useMetrics() {
  const { setSnapshot, setConnected } = useMetricsStore()

  useWebSocket(WS_URL, {
    onMessage: (data) => setSnapshot(data as MetricsSnapshot),
    onConnect: () => setConnected(true),
    onDisconnect: () => setConnected(false),
  })
}
