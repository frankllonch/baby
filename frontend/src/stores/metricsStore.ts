import { create } from 'zustand'
import type { MetricsSnapshot } from '@/types/metrics'

const HISTORY = 60

interface MetricsState {
  snapshot: MetricsSnapshot | null
  connected: boolean
  cpuHistory: number[]
  memHistory: number[]
  netRecvHistory: number[]
  netSentHistory: number[]
  setSnapshot: (s: MetricsSnapshot) => void
  setConnected: (c: boolean) => void
}

const push = (arr: number[], val: number) => [...arr, val].slice(-HISTORY)

export const useMetricsStore = create<MetricsState>((set, get) => ({
  snapshot: null,
  connected: false,
  cpuHistory: [],
  memHistory: [],
  netRecvHistory: [],
  netSentHistory: [],

  setSnapshot: (s) => {
    const { cpuHistory, memHistory, netRecvHistory, netSentHistory } = get()
    set({
      snapshot: s,
      cpuHistory: push(cpuHistory, s.cpu.total_percent),
      memHistory: push(memHistory, s.memory.percent),
      netRecvHistory: push(netRecvHistory, s.network.bytes_recv_sec),
      netSentHistory: push(netSentHistory, s.network.bytes_sent_sec),
    })
  },

  setConnected: (connected) => set({ connected }),
}))
