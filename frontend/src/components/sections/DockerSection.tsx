import { motion } from 'framer-motion'
import type { DockerSnapshot } from '@/types/devenv'
import SectionWrapper from './SectionWrapper'
import FetchErrorCard from '@/components/ui/FetchErrorCard'

interface Props {
  data: DockerSnapshot | undefined
  loading: boolean
  fetchError?: string | null
  isPinned?: boolean
  onPin?: () => void
}

function StatusDot({ state }: { state: string }) {
  const running = state === 'running'
  return (
    <motion.span
      className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${running ? 'bg-baby-green' : 'bg-baby-muted'}`}
      animate={running ? { opacity: [1, 0.3, 1] } : {}}
      transition={{ repeat: Infinity, duration: 2 }}
    />
  )
}

function StatCard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="baby-card">
      <div className="baby-label">{label}</div>
      <div className="baby-value mt-1">{value}</div>
      {sub && <div className="text-[10px] text-baby-dim mt-0.5">{sub}</div>}
    </div>
  )
}

export default function DockerSection({ data, loading, fetchError, isPinned, onPin }: Props) {
  const status = data?.tool.status ?? 'unavailable'

  return (
    <SectionWrapper id="docker" title="Docker" status={status} delay={0.1} isPinned={isPinned} onPin={onPin}>
      {loading && !data && (
        <div className="baby-card text-baby-dim text-[10px] tracking-widest animate-pulse">
          LOADING...
        </div>
      )}

      {!loading && fetchError && !data && (
        <FetchErrorCard error={fetchError} />
      )}

      {!loading && !fetchError && data?.tool.status === 'unavailable' && (
        <div className="baby-card flex items-center gap-3 py-6">
          <span className="text-baby-dim text-[10px] tracking-widest">DOCKER UNAVAILABLE</span>
          {data.tool.reason && (
            <span className="text-[10px] text-baby-dim opacity-60">— {data.tool.reason}</span>
          )}
        </div>
      )}

      {data && data.tool.status !== 'unavailable' && (
        <div className="space-y-3">
          {/* Summary row */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <StatCard
              label="CONTAINERS"
              value={data.containers.length}
              sub={`${data.containers_running} running`}
            />
            <StatCard label="IMAGES"   value={data.images.length} />
            <StatCard label="VOLUMES"  value={data.volumes.length} />
            <StatCard label="NETWORKS" value={data.networks.length} />
          </div>

          {/* Container list */}
          {data.containers.length > 0 && (
            <div className="baby-card">
              <div className="baby-label mb-3">CONTAINERS</div>
              <div className="space-y-0 max-h-56 overflow-auto">
                {data.containers.map((c) => (
                  <div
                    key={c.id}
                    className="flex items-center gap-3 text-[11px] py-2 border-b border-baby-border/30 last:border-0"
                  >
                    <StatusDot state={c.state} />
                    <span className="text-baby-text font-medium truncate flex-1">{c.name}</span>
                    <span className="text-baby-dim truncate flex-1 hidden md:block">{c.image}</span>
                    <span className="text-baby-dim shrink-0 tabular-nums">{c.status}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Image list */}
          {data.images.length > 0 && (
            <div className="baby-card">
              <div className="baby-label mb-3">IMAGES</div>
              <div className="space-y-0 max-h-40 overflow-auto">
                {data.images.map((img) => (
                  <div
                    key={img.id}
                    className="flex items-center gap-3 text-[11px] py-1.5 border-b border-baby-border/30 last:border-0"
                  >
                    <span className="text-baby-text truncate flex-1">
                      {img.repository}:{img.tag}
                    </span>
                    <span className="text-baby-dim shrink-0 tabular-nums">{img.size}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </SectionWrapper>
  )
}
