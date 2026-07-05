import SectionWrapper from './SectionWrapper'
import Dashboard from '@/pages/Dashboard'

interface Props { isPinned?: boolean; onPin?: () => void }

export default function MonitoringSection({ isPinned, onPin }: Props = {}) {
  return (
    <SectionWrapper id="system" title="System Monitoring" delay={0.05} isPinned={isPinned} onPin={onPin}>
      <Dashboard />
    </SectionWrapper>
  )
}
