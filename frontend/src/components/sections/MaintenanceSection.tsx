import { useState } from 'react'
import SectionWrapper from './SectionWrapper'
import ActionCard from '@/components/maintenance/ActionCard'
import DiscoveryPanel from '@/components/maintenance/DiscoveryPanel'
import AuditLog from '@/components/maintenance/AuditLog'
import FetchErrorCard from '@/components/ui/FetchErrorCard'
import { useMaintenanceCapabilities } from '@/hooks/useMaintenance'

interface Props { isPinned?: boolean; onPin?: () => void }

export default function MaintenanceSection({ isPinned, onPin }: Props = {}) {
  const { capabilities, loading, error } = useMaintenanceCapabilities()
  const [auditKey, setAuditKey] = useState(0)

  const refreshAudit = () => setAuditKey((k) => k + 1)

  const overallStatus =
    capabilities.every((c) => c.status === 'available') ? 'available' :
    capabilities.some((c) => c.status === 'available')  ? 'degraded'  :
    'unavailable'

  return (
    <SectionWrapper
      id="maintenance"
      title="Maintenance"
      status={loading ? undefined : (overallStatus as any)}
      delay={0.35}
      isPinned={isPinned}
      onPin={onPin}
    >
      {/* ── Loading state ───────────────────────────────────────────── */}
      {loading && (
        <div className="baby-card text-baby-dim text-[10px] tracking-widest animate-pulse">
          LOADING...
        </div>
      )}

      {/* ── Error state ─────────────────────────────────────────────── */}
      {!loading && error && (
        <FetchErrorCard error={error} hint="Maintenance tools require the baby backend to be running." />
      )}

      {/* ── Action cards ────────────────────────────────────────────── */}
      {!loading && capabilities.length > 0 && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {capabilities.map((cap) => (
              <ActionCard
                key={cap.action_id}
                capability={cap}
                onExecuted={refreshAudit}
              />
            ))}
          </div>

          {/* ── Discovery tools ────────────────────────────────────── */}
          <div>
            <div className="text-[9px] text-baby-dim tracking-[0.2em] mb-3 uppercase">
              Discovery Tools
            </div>
            <DiscoveryPanel />
          </div>

          {/* ── Audit log ──────────────────────────────────────────── */}
          <div>
            <div className="text-[9px] text-baby-dim tracking-[0.2em] mb-3 uppercase">
              History
            </div>
            <AuditLog refreshKey={auditKey} />
          </div>
        </div>
      )}
    </SectionWrapper>
  )
}
