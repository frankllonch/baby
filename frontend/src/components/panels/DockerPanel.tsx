import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'

interface Container {
  ID: string
  Names: string
  Image: string
  Status: string
  State: string
}

interface Image {
  ID: string
  Repository: string
  Tag: string
  Size: string
}

export default function DockerPanel() {
  const [containers,    setContainers]    = useState<Container[]>([])
  const [images,        setImages]        = useState<Image[]>([])
  const [loading,       setLoading]       = useState(false)
  const [actionLoading, setActionLoading] = useState<string | null>(null)

  const load = async () => {
    setLoading(true)
    try {
      const [c, i] = await Promise.all([
        fetch('/api/docker/containers').then((r) => r.json()),
        fetch('/api/docker/images').then((r) => r.json()),
      ])
      setContainers(c)
      setImages(i)
    } catch {}
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const containerAction = async (id: string, action: string) => {
    setActionLoading(`${action}:${id}`)
    await fetch(`/api/docker/containers/${id}/${action}`, { method: 'POST' })
    await load()
    setActionLoading(null)
  }

  const prune = async () => {
    setActionLoading('prune')
    await fetch('/api/docker/prune', { method: 'POST' })
    await load()
    setActionLoading(null)
  }

  const running = containers.filter((c) => c.State === 'running').length

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <div className="forge-card">
          <div className="forge-label">CONTAINERS</div>
          <div className="forge-value mt-1">{containers.length}</div>
          <div className="text-[10px] text-forge-dim mt-1">{running} running</div>
        </div>
        <div className="forge-card">
          <div className="forge-label">IMAGES</div>
          <div className="forge-value mt-1">{images.length}</div>
        </div>
      </div>

      <div className="forge-card">
        <div className="flex items-center justify-between mb-4">
          <div className="forge-label">CONTAINERS</div>
          <div className="flex gap-2">
            <button className="forge-btn" onClick={load} disabled={loading}>REFRESH</button>
            <button className="forge-btn-danger" onClick={prune} disabled={!!actionLoading}>
              {actionLoading === 'prune' ? 'PRUNING...' : 'PRUNE ALL'}
            </button>
          </div>
        </div>
        <div className="space-y-0.5 max-h-72 overflow-auto">
          {containers.map((c) => (
            <div key={c.ID} className="flex items-center gap-3 text-[11px] py-2 border-b border-forge-border/30">
              <motion.span
                className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${c.State === 'running' ? 'bg-forge-green' : 'bg-forge-muted'}`}
                animate={c.State === 'running' ? { opacity: [1, 0.3, 1] } : {}}
                transition={{ repeat: Infinity, duration: 2 }}
              />
              <span className="text-forge-text flex-1 truncate">{c.Names}</span>
              <span className="text-forge-dim flex-1 truncate">{c.Image}</span>
              <div className="flex gap-1 flex-shrink-0">
                {c.State !== 'running' && (
                  <button className="forge-btn py-0.5 text-[9px]" onClick={() => containerAction(c.ID, 'start')} disabled={!!actionLoading}>START</button>
                )}
                {c.State === 'running' && (
                  <button className="forge-btn py-0.5 text-[9px]" onClick={() => containerAction(c.ID, 'stop')} disabled={!!actionLoading}>STOP</button>
                )}
                <button className="forge-btn py-0.5 text-[9px]" onClick={() => containerAction(c.ID, 'restart')} disabled={!!actionLoading}>RESTART</button>
              </div>
            </div>
          ))}
          {!loading && containers.length === 0 && (
            <div className="text-forge-dim text-[10px] tracking-widest text-center py-10">NO CONTAINERS</div>
          )}
        </div>
      </div>
    </div>
  )
}
