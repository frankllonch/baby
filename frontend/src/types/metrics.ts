export interface CpuMetrics {
  total_percent: number
  per_core: number[]
  load_avg: number[]
  freq_current: number | null
  freq_max: number | null
  temperature: number | null
}

export interface MemoryMetrics {
  total: number
  available: number
  used: number
  percent: number
  swap_total: number
  swap_used: number
  swap_percent: number
}

export interface DiskMetrics {
  total: number
  used: number
  free: number
  percent: number
  read_bytes_sec: number
  write_bytes_sec: number
}

export interface NetworkMetrics {
  bytes_sent_sec: number
  bytes_recv_sec: number
  connections: number
}

export interface BatteryMetrics {
  percent: number | null
  charging: boolean | null
  time_left: number | null
  power_plugged: boolean | null
  cycle_count: number | null
  power_source: 'battery' | 'ac' | null
}

export interface GpuMetrics {
  available: boolean
  utilization: number | null
  memory_used: number | null
  memory_total: number | null
}

export interface ProcessInfo {
  pid: number
  name: string
  cpu_percent: number
  memory_mb: number
  memory_percent: number
  status: string
  username: string
  runtime_seconds: number | null
  icon: string | null
}

export interface MetricsSnapshot {
  cpu: CpuMetrics
  memory: MemoryMetrics
  disk: DiskMetrics
  network: NetworkMetrics
  battery: BatteryMetrics
  gpu: GpuMetrics
  processes: ProcessInfo[]
  processes_by_mem: ProcessInfo[]
}
