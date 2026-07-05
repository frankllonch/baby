import { create } from 'zustand'
import type { MetricsSnapshot } from '@/types/metrics'

const HISTORY = 60

function push(arr: number[], val: number): number[] {
  return [...arr, val].slice(-HISTORY)
}

interface MetricsState {
  snapshot: MetricsSnapshot | null
  connected: boolean

  // Per-metric sparkline history (last 60 samples = 60 s at 1 Hz)
  cpuHistory: number[]
  memHistory: number[]
  netRecvHistory: number[]
  netSentHistory: number[]
  diskReadHistory: number[]
  diskWriteHistory: number[]

  setSnapshot: (s: MetricsSnapshot) => void
  setConnected: (c: boolean) => void
}

export const useMetricsStore = create<MetricsState>((set, get) => ({
  snapshot: null,
  connected: false,

  cpuHistory: [],
  memHistory: [],
  netRecvHistory: [],
  netSentHistory: [],
  diskReadHistory: [],
  diskWriteHistory: [],

  setSnapshot: (s) => {
    const { cpuHistory, memHistory, netRecvHistory, netSentHistory,
            diskReadHistory, diskWriteHistory } = get()
    set({
      snapshot: s,
      cpuHistory:      push(cpuHistory,      s.cpu.total_percent),
      memHistory:      push(memHistory,       s.memory.percent),
      netRecvHistory:  push(netRecvHistory,   s.network.bytes_recv_sec),
      netSentHistory:  push(netSentHistory,   s.network.bytes_sent_sec),
      diskReadHistory: push(diskReadHistory,  s.disk.read_bytes_sec),
      diskWriteHistory:push(diskWriteHistory, s.disk.write_bytes_sec),
    })
  },

  setConnected: (connected) => set({ connected }),
}))
