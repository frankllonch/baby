import { useMetricsStore } from '@/stores/metricsStore'
import AnalogGauge from '@/components/dashboard/AnalogGauge'
import MetricCard from '@/components/dashboard/MetricCard'
import SparkLine from '@/components/dashboard/SparkLine'
import BarGauge from '@/components/dashboard/BarGauge'
import ProcessRanking from '@/components/dashboard/ProcessRanking'

// ─── formatters ──────────────────────────────────────────────────────────────

function fmtBytes(b: number, decimals = 1): string {
  if (b >= 1e9) return `${(b / 1e9).toFixed(decimals)} GB`
  if (b >= 1e6) return `${(b / 1e6).toFixed(decimals)} MB`
  if (b >= 1e3) return `${(b / 1e3).toFixed(0)} KB`
  return `${b.toFixed(0)} B`
}

function fmtRate(b: number): string { return `${fmtBytes(b)}/s` }
function fmtGiB(b: number): string  { return `${(b / 1_073_741_824).toFixed(1)} GB` }

function fmtTime(s: number | null): string {
  if (s === null || s <= 0) return '—'
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  return h > 0 ? `${h}h ${m}m` : `${m}m`
}

// ─── sub-sections ─────────────────────────────────────────────────────────────

function CpuCores({ perCore }: { perCore: number[] }) {
  return (
    <div className="baby-card">
      <div className="baby-label mb-3">CPU cores</div>
      <div className="flex gap-1.5 flex-wrap">
        {perCore.map((pct, i) => {
          const fill = pct > 85 ? '#ef4444' : pct > 60 ? '#f59e0b' : '#ffffff'
          return (
            <div key={i} className="flex flex-col items-center gap-1">
              <div className="w-7 bg-baby-muted rounded-sm overflow-hidden relative" style={{ height: 40 }}>
                <div
                  className="absolute bottom-0 w-full rounded-sm transition-all duration-300"
                  style={{ height: `${pct}%`, background: fill }}
                />
              </div>
              <div className="text-[8px] text-baby-dim tabular-nums">{i}</div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function MemoryDetail() {
  const snap = useMetricsStore((s) => s.snapshot)
  const history = useMetricsStore((s) => s.memHistory)
  if (!snap) return null
  const { memory } = snap
  const hasSwap = memory.swap_total > 0

  return (
    <div className="baby-card space-y-3">
      <div className="baby-label">Memory</div>
      <div className="space-y-2">
        <BarGauge
          label="RAM"
          value={memory.percent}
          detail={`${fmtGiB(memory.used)} / ${fmtGiB(memory.total)}`}
        />
        {hasSwap && (
          <BarGauge
            label="SWAP"
            value={memory.swap_percent}
            detail={fmtGiB(memory.swap_used)}
          />
        )}
      </div>
      <SparkLine data={history} height={32} />
    </div>
  )
}

function NetworkDetail() {
  const snap = useMetricsStore((s) => s.snapshot)
  const recvHistory = useMetricsStore((s) => s.netRecvHistory)
  const sentHistory = useMetricsStore((s) => s.netSentHistory)
  if (!snap) return null
  const { network } = snap

  return (
    <div className="baby-card space-y-3">
      <div className="baby-label">Network</div>
      <div className="space-y-2">
        <div className="flex items-center justify-between text-[11px]">
          <span className="text-baby-dim tracking-widest text-[9px]">↓ Recv</span>
          <span className="text-baby-text tabular-nums">{fmtRate(network.bytes_recv_sec)}</span>
        </div>
        <SparkLine data={recvHistory} height={24} color="#22c55e" />
        <div className="flex items-center justify-between text-[11px] mt-1">
          <span className="text-baby-dim tracking-widest text-[9px]">↑ Sent</span>
          <span className="text-baby-text tabular-nums">{fmtRate(network.bytes_sent_sec)}</span>
        </div>
        <SparkLine data={sentHistory} height={24} color="rgba(255,255,255,0.35)" />
        {network.connections > 0 && (
          <div className="flex items-center justify-between pt-1">
            <span className="text-[9px] text-baby-dim tracking-widest">Connections</span>
            <span className="text-[10px] text-baby-dim tabular-nums">{network.connections}</span>
          </div>
        )}
      </div>
    </div>
  )
}

function DiskDetail() {
  const snap = useMetricsStore((s) => s.snapshot)
  const readHistory  = useMetricsStore((s) => s.diskReadHistory)
  const writeHistory = useMetricsStore((s) => s.diskWriteHistory)
  if (!snap) return null
  const { disk } = snap

  return (
    <div className="baby-card space-y-3">
      <div className="baby-label">Disk</div>
      <BarGauge
        label="USED"
        value={disk.percent}
        detail={`${fmtGiB(disk.free)} free`}
      />
      <div className="space-y-2 pt-1">
        <div className="flex items-center justify-between">
          <span className="text-[9px] text-baby-dim tracking-widest">Read</span>
          <span className="text-[10px] text-baby-text tabular-nums">{fmtRate(disk.read_bytes_sec)}</span>
        </div>
        <SparkLine data={readHistory}  height={20} color="#ffffff" />
        <div className="flex items-center justify-between">
          <span className="text-[9px] text-baby-dim tracking-widest">Write</span>
          <span className="text-[10px] text-baby-text tabular-nums">{fmtRate(disk.write_bytes_sec)}</span>
        </div>
        <SparkLine data={writeHistory} height={20} color="rgba(255,255,255,0.35)" />
      </div>
    </div>
  )
}

function BatteryDetail() {
  const snap = useMetricsStore((s) => s.snapshot)
  if (!snap) return null
  const { battery } = snap

  if (battery.percent === null) {
    return (
      <div className="baby-card flex flex-col justify-center items-center py-6">
        <div className="baby-label mb-2">Battery</div>
        <div className="text-[10px] text-baby-dim tracking-widest">Not available</div>
      </div>
    )
  }

  const sourceLabel = battery.power_source === 'ac'
    ? 'AC POWER'
    : battery.power_source === 'battery'
    ? 'BATTERY'
    : null

  return (
    <div className="baby-card space-y-3">
      <div className="flex items-center justify-between">
        <div className="baby-label">Battery</div>
        {sourceLabel && (
          <span className={[
            'text-[9px] tracking-widest px-1.5 py-0.5 border rounded-sm',
            battery.power_source === 'ac'
              ? 'border-baby-green/40 text-baby-green'
              : 'border-baby-border text-baby-dim',
          ].join(' ')}>
            {sourceLabel}
          </span>
        )}
      </div>
      <BarGauge
        label="CHARGE"
        value={battery.percent}
        accent={battery.percent < 15 ? 'red' : battery.percent < 25 ? 'amber' : 'default'}
      />
      <div className="grid grid-cols-2 gap-x-4 gap-y-1 pt-1">
        {battery.time_left !== null && (
          <Stat label="TIME LEFT" value={fmtTime(battery.time_left)} />
        )}
        {battery.charging !== null && (
          <Stat label="STATUS" value={battery.charging ? 'CHARGING' : 'DISCHARGING'} />
        )}
        {battery.cycle_count !== null && (
          <Stat label="CYCLES" value={String(battery.cycle_count)} />
        )}
      </div>
    </div>
  )
}

function GpuDetail() {
  const snap = useMetricsStore((s) => s.snapshot)
  if (!snap?.gpu?.available) return null
  const { gpu } = snap

  return (
    <div className="baby-card space-y-3">
      <div className="baby-label">GPU</div>
      {gpu.utilization !== null && (
        <BarGauge label="UTIL" value={gpu.utilization * 100} />
      )}
      {gpu.memory_used !== null && gpu.memory_total !== null && gpu.memory_total > 0 && (
        <BarGauge
          label="VRAM"
          value={(gpu.memory_used / gpu.memory_total) * 100}
          detail={`${fmtGiB(gpu.memory_used)} / ${fmtGiB(gpu.memory_total)}`}
        />
      )}
    </div>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-[8px] text-baby-dim tracking-widest">{label}</div>
      <div className="text-[10px] text-baby-text mt-0.5">{value}</div>
    </div>
  )
}

// ─── page ─────────────────────────────────────────────────────────────────────

export default function Dashboard() {
  const snapshot         = useMetricsStore((s) => s.snapshot)
  const cpuHistory       = useMetricsStore((s) => s.cpuHistory)
  const memHistory       = useMetricsStore((s) => s.memHistory)
  const netRecvHistory   = useMetricsStore((s) => s.netRecvHistory)
  const diskReadHistory  = useMetricsStore((s) => s.diskReadHistory)

  if (!snapshot) {
    return (
      <div className="flex items-center justify-center h-full text-baby-dim text-[10px] tracking-widest animate-pulse">
        CONNECTING TO baby...
      </div>
    )
  }

  const { cpu, memory, disk, network, battery, gpu } = snapshot
  const hasBattery = battery.percent !== null
  const hasGpu     = gpu.available

  return (
    <div className="space-y-3">

      {/* ── Row 1: Analog gauges ─────────────────────────────────────────── */}
      <div className="baby-card">
        <div className="baby-label mb-5">System status</div>
        <div className="flex items-center justify-around flex-wrap gap-6 pb-1">
          <AnalogGauge value={cpu.total_percent}  label="CPU"    />
          <AnalogGauge value={memory.percent}     label="Memory" />
          <AnalogGauge value={disk.percent}       label="Disk"   />
          {hasBattery && (
            <AnalogGauge value={battery.percent!} label="Battery" />
          )}
          {hasGpu && gpu.utilization !== null && (
            <AnalogGauge value={gpu.utilization * 100} label="Gpu" />
          )}
          {cpu.temperature !== null && (
            <AnalogGauge value={cpu.temperature} max={120} label="Temp" unit="°C" />
          )}
        </div>
      </div>

      {/* ── Row 2: Four summary cards ────────────────────────────────────── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <MetricCard
          label="CPU"
          value={`${cpu.total_percent.toFixed(1)}%`}
          subvalue={`load ${cpu.load_avg[0].toFixed(2)} · ${cpu.per_core.length} cores`}
          accent={cpu.total_percent > 85 ? 'red' : cpu.total_percent > 65 ? 'amber' : 'default'}
        >
          <SparkLine data={cpuHistory} />
        </MetricCard>

        <MetricCard
          label="Memory"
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
          label="Disk"
          value={`${disk.percent.toFixed(1)}%`}
          subvalue={`R ${fmtRate(disk.read_bytes_sec)}  W ${fmtRate(disk.write_bytes_sec)}`}
          accent={disk.percent > 90 ? 'red' : disk.percent > 75 ? 'amber' : 'default'}
        >
          <SparkLine data={diskReadHistory} color="#ffffff" />
        </MetricCard>
      </div>

      {/* ── Row 3: CPU cores + Memory detail ────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
        <CpuCores perCore={cpu.per_core} />
        <MemoryDetail />
      </div>

      {/* ── Row 4: Network + Disk I/O ───────────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
        <NetworkDetail />
        <DiskDetail />
      </div>

      {/* ── Row 5: Battery + GPU (only when present) ────────────────────── */}
      {(hasBattery || hasGpu) && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
          <BatteryDetail />
          {hasGpu ? <GpuDetail /> : <div />}
        </div>
      )}

      {/* ── Row 6: Process ranking ──────────────────────────────────────── */}
      <ProcessRanking />

    </div>
  )
}
