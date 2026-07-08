import HealthPanel from '@/components/panels/HealthPanel'

export default function Health() {
  return (
    <div className="space-y-4">
      <div className="baby-label">System Health</div>
      <HealthPanel />
    </div>
  )
}
