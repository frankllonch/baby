import { useMetricsStore } from '@/stores/metricsStore'
import AnalogGauge from '@/components/dashboard/AnalogGauge'
import MetricCard from '@/components/dashboard/MetricCard'
import ProcessTable from '@/components/dashboard/ProcessTable'
import SparkLine from '@/components/dashboard/SparkLine'

function fmtRate(bytes: number): string {
  if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB/s`
  if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB/s`
  if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(0)} KB/s`
  return `${bytes.toFixed(0)} B/s`
}

function fmtGiB(bytes: number): string {
  return `${(bytes / 1_073_741_824).toFixed(1)} GB`
}

export default function Dashboard() {
  const { snapshot, cpuHistory, memHistory, netRecvHistory, netSentHistory } = useMetricsStore()

  if (!snapshot) {
    return (
      <div className="flex items-center justify-center h-full text-forge-dim text-[10px] tracking-widest animate-pulse">
        CONNECTING TO FORGE...
      </div>
    )
  }

  const { cpu, memory, disk, network, battery, gpu } = snapshot

  return (
    <div className="space-y-4">
      {/* Analog gauges */}
      <div className="forge-card">
        <div className="forge-label mb-6">SYSTEM STATUS</div>
        <div className="flex items-center justify-around flex-wrap gap-8 pb-2">
          <AnalogGauge value={cpu.total_percent}    label="CPU"    />
          <AnalogGauge value={memory.percent}       label="MEMORY" />
          <AnalogGauge value={disk.percent}         label="DISK"   />
          {battery.percent !== null && (
            <AnalogGauge value={battery.percent}    label="BATTERY" />
          )}
          {gpu.available && gpu.utilization !== null && (
            <AnalogGauge value={gpu.utilization * 100} label="GPU" />
          )}
          {cpu.temperature !== null && (
            <AnalogGauge value={cpu.temperature} max={120} label="TEMP" unit="°C" />
          )}
        </div>
      </div>

      {/* Metric cards with sparklines */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          label="CPU"
          value={`${cpu.total_percent.toFixed(1)}%`}
          subvalue={`load ${cpu.load_avg[0].toFixed(2)} · ${cpu.per_core.length} cores`}
          accent={cpu.total_percent > 85 ? 'red' : cpu.total_percent > 65 ? 'amber' : 'default'}
        >
          <SparkLine data={cpuHistory} />
        </MetricCard>

        <MetricCard
          label="MEMORY"
          value={`${memory.percent.toFixed(1)}%`}
          subvalue={`${fmtGiB(memory.used)} / ${fmtGiB(memory.total)}`}
          accent={memory.percent > 85 ? 'red' : memory.percent > 70 ? 'amber' : 'default'}
        >
          <SparkLine data={memHistory} />
        </MetricCard>

        <MetricCard
          label="NET ↓"
          value={fmtRate(network.bytes_recv_sec)}
          subvalue={`↑ ${fmtRate(network.bytes_sent_sec)}`}
        >
          <SparkLine data={netRecvHistory} color="#22c55e" />
        </MetricCard>

        <MetricCard
          label="DISK"
          value={`${disk.percent.toFixed(1)}%`}
          subvalue={`${fmtGiB(disk.free)} free of ${fmtGiB(disk.total)}`}
          accent={disk.percent > 90 ? 'red' : disk.percent > 75 ? 'amber' : 'default'}
        >
          <SparkLine data={[disk.read_bytes_sec, disk.write_bytes_sec]} color="#d8d8d8" />
        </MetricCard>
      </div>

      {/* Per-core CPU bars */}
      <div className="forge-card">
        <div className="forge-label mb-3">CPU CORES</div>
        <div className="flex gap-1.5 flex-wrap">
          {cpu.per_core.map((pct, i) => (
            <div key={i} className="flex flex-col items-center gap-1">
              <div className="w-7 bg-forge-muted rounded-sm overflow-hidden relative" style={{ height: 44 }}>
                <div
                  className="absolute bottom-0 w-full rounded-sm transition-all duration-300"
                  style={{
                    height: `${pct}%`,
                    background: pct > 80 ? '#ef4444' : pct > 60 ? '#f59e0b' : '#d8d8d8',
                  }}
                />
              </div>
              <div className="text-[8px] text-forge-dim">{i}</div>
            </div>
          ))}
        </div>
      </div>

      <ProcessTable />
    </div>
  )
}
