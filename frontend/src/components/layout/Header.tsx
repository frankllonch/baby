import { motion } from 'framer-motion'
import { useMetricsStore } from '@/stores/metricsStore'

export default function Header() {
  const { connected, snapshot } = useMetricsStore()

  return (
    <header className="h-9 flex-shrink-0 border-b border-forge-border bg-forge-surface flex items-center justify-between px-4">
      <div className="flex items-center gap-2 text-[10px] text-forge-dim tracking-widest">
        <motion.span
          className={`w-1.5 h-1.5 rounded-full ${connected ? 'bg-forge-green' : 'bg-forge-red'}`}
          animate={connected ? { opacity: [1, 0.3, 1] } : { opacity: 1 }}
          transition={{ repeat: Infinity, duration: 2.5 }}
        />
        {connected ? 'LIVE' : 'DISCONNECTED'}
      </div>

      {snapshot && (
        <div className="flex items-center gap-5 text-[10px] text-forge-dim tracking-widest">
          <span>CPU <span className="text-forge-text">{snapshot.cpu.total_percent.toFixed(1)}%</span></span>
          <span>MEM <span className="text-forge-text">{snapshot.memory.percent.toFixed(1)}%</span></span>
          <span>DISK <span className="text-forge-text">{snapshot.disk.percent.toFixed(0)}%</span></span>
          {snapshot.battery.percent !== null && (
            <span>BAT <span className="text-forge-text">{snapshot.battery.percent.toFixed(0)}%{snapshot.battery.charging ? ' ⚡' : ''}</span></span>
          )}
        </div>
      )}
    </header>
  )
}
