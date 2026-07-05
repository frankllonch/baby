import { useMemo } from 'react'
import Header from '@/components/layout/Header'
import SectionNav from '@/components/layout/SectionNav'
import StartupStatus from '@/components/ui/StartupStatus'
import MonitoringSection from '@/components/sections/MonitoringSection'
import DockerSection from '@/components/sections/DockerSection'
import HomebrewSection from '@/components/sections/HomebrewSection'
import PythonSection from '@/components/sections/PythonSection'
import NodeSection from '@/components/sections/NodeSection'
import GitSection from '@/components/sections/GitSection'
import DiagnosticsSection from '@/components/sections/DiagnosticsSection'
import MaintenanceSection from '@/components/sections/MaintenanceSection'
import TelemetrySection from '@/components/sections/TelemetrySection'
import AISection from '@/components/sections/AISection'
import { useMetrics } from '@/hooks/useMetrics'
import { useDevenv } from '@/hooks/useDevenv'
import { usePinnedSections } from '@/hooks/usePinnedSections'

interface SectionDef {
  id: string
  render: (pinProps: { isPinned: boolean; onPin: () => void }) => React.ReactNode
}

function AppShell() {
  useMetrics()
  const devenv = useDevenv()
  const { isPinned, toggle } = usePinnedSections()

  const sections: SectionDef[] = useMemo(() => [
    {
      id: 'ai',
      render: (p) => <AISection {...p} />,
    },
    {
      id: 'monitoring',
      render: (p) => <MonitoringSection {...p} />,
    },
    {
      id: 'telemetry',
      render: (p) => <TelemetrySection {...p} />,
    },
    {
      id: 'docker',
      render: (p) => (
        <DockerSection
          data={devenv.data?.docker}
          loading={devenv.loading}
          fetchError={devenv.error}
          {...p}
        />
      ),
    },
    {
      id: 'homebrew',
      render: (p) => (
        <HomebrewSection
          data={devenv.data?.homebrew}
          loading={devenv.loading}
          fetchError={devenv.error}
          {...p}
        />
      ),
    },
    {
      id: 'python',
      render: (p) => (
        <PythonSection
          data={devenv.data?.python}
          loading={devenv.loading}
          fetchError={devenv.error}
          {...p}
        />
      ),
    },
    {
      id: 'node',
      render: (p) => (
        <NodeSection
          data={devenv.data?.node}
          loading={devenv.loading}
          fetchError={devenv.error}
          {...p}
        />
      ),
    },
    {
      id: 'git',
      render: (p) => (
        <GitSection
          data={devenv.data?.git}
          loading={devenv.loading}
          fetchError={devenv.error}
          {...p}
        />
      ),
    },
    {
      id: 'diagnostics',
      render: (p) => <DiagnosticsSection {...p} />,
    },
    {
      id: 'maintenance',
      render: (p) => <MaintenanceSection {...p} />,
    },
  ], [devenv.data, devenv.loading, devenv.error])

  // Pinned sections float to the top; within each group original order is preserved
  const sorted = useMemo(() => {
    const pinned   = sections.filter(s => isPinned(s.id))
    const unpinned = sections.filter(s => !isPinned(s.id))
    return [...pinned, ...unpinned]
  }, [sections, isPinned])

  return (
    <div className="flex flex-col h-screen bg-baby-bg text-baby-text overflow-hidden">
      <Header />
      <SectionNav />
      <main className="flex-1 overflow-auto">
        <div className="max-w-6xl mx-auto p-4 space-y-10">
          <StartupStatus />

          {/* Python + Node are kept side-by-side when both are adjacent */}
          {renderSections(sorted, isPinned, toggle)}

          <div className="h-8" />
        </div>
      </main>
    </div>
  )
}

function renderSections(
  sections: SectionDef[],
  isPinned: (id: string) => boolean,
  toggle: (id: string) => void,
) {
  const out: React.ReactNode[] = []
  let i = 0
  while (i < sections.length) {
    const s = sections[i]
    // Pair python + node side by side when they appear consecutively
    const next = sections[i + 1]
    if (
      (s.id === 'python' && next?.id === 'node') ||
      (s.id === 'node'   && next?.id === 'python')
    ) {
      out.push(
        <div key={`${s.id}-${next.id}`} className="grid grid-cols-1 lg:grid-cols-2 gap-10">
          {s.render({ isPinned: isPinned(s.id), onPin: () => toggle(s.id) })}
          {next.render({ isPinned: isPinned(next.id), onPin: () => toggle(next.id) })}
        </div>
      )
      i += 2
    } else {
      out.push(
        <div key={s.id}>
          {s.render({ isPinned: isPinned(s.id), onPin: () => toggle(s.id) })}
        </div>
      )
      i += 1
    }
  }
  return out
}

export default function App() {
  return <AppShell />
}
