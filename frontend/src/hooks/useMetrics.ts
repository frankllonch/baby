import { config } from '@/config'
import { useWebSocket } from '@/hooks/useWebSocket'
import { useMetricsStore } from '@/stores/metricsStore'
import type { MetricsSnapshot } from '@/types/metrics'

export function useMetrics() {
  const { setSnapshot, setConnected } = useMetricsStore()

  useWebSocket(config.ws.metricsUrl, {
    onMessage: (data) => setSnapshot(data as MetricsSnapshot),
    onConnect: () => setConnected(true),
    onDisconnect: () => setConnected(false),
  })
}
