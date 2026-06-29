import { useEffect, useState } from 'react'

interface HomebrewData {
  formulae: string[]
  casks: string[]
  outdated: Array<{ name: string; installed_versions?: string[]; current_version?: string }>
  services: Array<{ name: string; status: string }>
}

export default function HomebrewPanel() {
  const [data,         setData]         = useState<HomebrewData | null>(null)
  const [loading,      setLoading]      = useState(true)
  const [actionOutput, setActionOutput] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const [formulae, casks, outdated, services] = await Promise.all([
        fetch('/api/homebrew/formulae').then((r) => r.json()),
        fetch('/api/homebrew/casks').then((r) => r.json()),
        fetch('/api/homebrew/outdated').then((r) => r.json()),
        fetch('/api/homebrew/services').then((r) => r.json()),
      ])
      setData({ formulae, casks, outdated, services })
    } catch {}
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const runAction = async (endpoint: string, label: string) => {
    setActionOutput(`Running ${label}...`)
    try {
      const res  = await fetch(endpoint, { method: 'POST' })
      const json = await res.json()
      setActionOutput((json.output as string) || 'Done.')
    } catch (e) {
      setActionOutput(String(e))
    }
    load()
  }

  const stats = [
    { label: 'FORMULAE', value: data?.formulae.length },
    { label: 'CASKS',    value: data?.casks.length },
    { label: 'OUTDATED', value: data?.outdated.length },
    { label: 'SERVICES', value: data?.services.length },
  ]

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map(({ label, value }) => (
          <div key={label} className="forge-card">
            <div className="forge-label">{label}</div>
            <div className="forge-value mt-1">{loading ? '…' : (value ?? '—')}</div>
          </div>
        ))}
      </div>

      <div className="forge-card">
        <div className="forge-label mb-4">ACTIONS</div>
        <div className="flex gap-2 flex-wrap">
          <button className="forge-btn" onClick={() => runAction('/api/homebrew/update',  'brew update')}>UPDATE</button>
          <button className="forge-btn" onClick={() => runAction('/api/homebrew/upgrade', 'brew upgrade')}>UPGRADE</button>
          <button className="forge-btn" onClick={() => runAction('/api/homebrew/cleanup', 'brew cleanup')}>CLEANUP</button>
          <button className="forge-btn" onClick={load}>REFRESH</button>
        </div>
        {actionOutput && (
          <pre className="mt-4 text-[10px] text-forge-dim bg-black border border-forge-border rounded-sm p-3 max-h-44 overflow-auto whitespace-pre-wrap">
            {actionOutput}
          </pre>
        )}
      </div>

      {data && data.outdated.length > 0 && (
        <div className="forge-card">
          <div className="forge-label mb-3">OUTDATED</div>
          <div className="space-y-0.5 max-h-60 overflow-auto">
            {data.outdated.map((pkg, i) => (
              <div key={i} className="text-[11px] flex items-center gap-3 py-1.5 border-b border-forge-border/30">
                <span className="text-forge-text flex-1">{pkg.name}</span>
                <span className="text-forge-dim">
                  {pkg.installed_versions?.join(', ') ?? '?'} → {pkg.current_version ?? '?'}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
