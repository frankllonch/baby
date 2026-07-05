import type { HomebrewSnapshot } from '@/types/devenv'
import SectionWrapper from './SectionWrapper'
import FetchErrorCard from '@/components/ui/FetchErrorCard'

interface Props {
  data: HomebrewSnapshot | undefined
  loading: boolean
  fetchError?: string | null
  isPinned?: boolean
  onPin?: () => void
}

function ServiceStatus({ status }: { status: string }) {
  const color =
    status === 'started' ? 'text-baby-green' :
    status === 'error'   ? 'text-baby-red'   :
    'text-baby-dim'
  return <span className={`text-[9px] tracking-widest uppercase ${color}`}>{status}</span>
}

export default function HomebrewSection({ data, loading, fetchError, isPinned, onPin }: Props) {
  const status = data?.tool.status ?? 'unavailable'

  return (
    <SectionWrapper id="homebrew" title="Homebrew" status={status} delay={0.15} isPinned={isPinned} onPin={onPin}>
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
          <span className="text-baby-dim text-[10px] tracking-widest">HOMEBREW UNAVAILABLE</span>
          {data.tool.reason && (
            <span className="text-[10px] text-baby-dim opacity-60">— {data.tool.reason}</span>
          )}
        </div>
      )}

      {data && data.tool.status !== 'unavailable' && (
        <div className="space-y-3">
          {/* Stats */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {[
              { label: 'FORMULAE', value: data.formulae_count },
              { label: 'CASKS',    value: data.casks_count },
              { label: 'OUTDATED', value: data.outdated.length },
              { label: 'SERVICES', value: data.services.length },
            ].map(({ label, value }) => (
              <div key={label} className="baby-card">
                <div className="baby-label">{label}</div>
                <div className="baby-value mt-1">{value}</div>
              </div>
            ))}
          </div>

          {/* Outdated packages */}
          {data.outdated.length > 0 && (
            <div className="baby-card">
              <div className="baby-label mb-3">
                OUTDATED PACKAGES
                <span className="ml-2 text-baby-amber">{data.outdated.length}</span>
              </div>
              <div className="space-y-0 max-h-48 overflow-auto">
                {data.outdated.map((pkg) => (
                  <div
                    key={pkg.name}
                    className="flex items-center gap-3 text-[11px] py-1.5 border-b border-baby-border/30 last:border-0"
                  >
                    <span className="text-baby-text flex-1">{pkg.name}</span>
                    <span className="text-baby-dim tabular-nums">
                      {pkg.installed}
                      <span className="text-baby-amber mx-1">→</span>
                      {pkg.available}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Services */}
          {data.services.length > 0 && (
            <div className="baby-card">
              <div className="baby-label mb-3">SERVICES</div>
              <div className="space-y-0 max-h-40 overflow-auto">
                {data.services.map((svc) => (
                  <div
                    key={svc.name}
                    className="flex items-center justify-between text-[11px] py-1.5 border-b border-baby-border/30 last:border-0"
                  >
                    <span className="text-baby-text">{svc.name}</span>
                    <ServiceStatus status={svc.status} />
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
