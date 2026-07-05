import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useHugeFolderScan, useDuplicateScan } from '@/hooks/useMaintenance'
import type { HugeFolder, DuplicateGroup } from '@/types/maintenance'

function fmtBytes(b: number): string {
  if (b >= 1_073_741_824) return `${(b / 1_073_741_824).toFixed(2)} GB`
  if (b >= 1_048_576)     return `${(b / 1_048_576).toFixed(1)} MB`
  if (b >= 1_024)         return `${(b / 1_024).toFixed(0)} KB`
  return `${b} B`
}

function basename(path: string): string {
  return path.split('/').pop() ?? path
}

// ── Huge Folders ──────────────────────────────────────────────────────────────

function HugeFolderRow({ folder }: { folder: HugeFolder }) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-baby-border/30 last:border-0 gap-3 min-w-0">
      <div className="min-w-0 flex-1">
        <div className="text-[11px] text-baby-text truncate">{basename(folder.path)}</div>
        <div className="text-[9px] text-baby-dim truncate">{folder.path}</div>
      </div>
      <span className="text-[11px] text-baby-text tabular-nums shrink-0">
        {fmtBytes(folder.size_bytes)}
      </span>
    </div>
  )
}

function HugeFoldersPanel() {
  const { scan, loading, error, run, reset } = useHugeFolderScan()
  const [path, setPath]     = useState('~')
  const [minGb, setMinGb]   = useState(0.1)
  const [depth, setDepth]   = useState(4)

  return (
    <div className="baby-card space-y-3">
      <div className="flex items-center justify-between">
        <div className="baby-label">LARGE FOLDERS</div>
        <span className="text-[9px] text-baby-dim tracking-widest">ANALYSIS ONLY</span>
      </div>

      <div className="grid grid-cols-3 gap-2">
        <div>
          <div className="text-[9px] text-baby-dim mb-1 tracking-widest">PATH</div>
          <input
            value={path}
            onChange={(e) => setPath(e.target.value)}
            className="w-full bg-baby-muted border border-baby-border rounded-sm px-2 py-1 text-[11px] text-baby-text focus:outline-none focus:border-baby-accent/40"
          />
        </div>
        <div>
          <div className="text-[9px] text-baby-dim mb-1 tracking-widest">MIN (GB)</div>
          <input
            type="number"
            min={0.01} step={0.1}
            value={minGb}
            onChange={(e) => setMinGb(parseFloat(e.target.value) || 0.1)}
            className="w-full bg-baby-muted border border-baby-border rounded-sm px-2 py-1 text-[11px] text-baby-text focus:outline-none focus:border-baby-accent/40"
          />
        </div>
        <div>
          <div className="text-[9px] text-baby-dim mb-1 tracking-widest">DEPTH</div>
          <input
            type="number"
            min={1} max={6} step={1}
            value={depth}
            onChange={(e) => setDepth(parseInt(e.target.value) || 4)}
            className="w-full bg-baby-muted border border-baby-border rounded-sm px-2 py-1 text-[11px] text-baby-text focus:outline-none focus:border-baby-accent/40"
          />
        </div>
      </div>

      <div className="flex gap-2">
        <button
          className="baby-btn flex-1 text-center"
          disabled={loading}
          onClick={() => run({ path, min_size_gb: minGb, max_depth: depth })}
        >
          {loading ? 'SCANNING...' : 'SCAN'}
        </button>
        {scan && (
          <button className="baby-btn" onClick={reset}>CLEAR</button>
        )}
      </div>

      {error && (
        <div className="text-[10px] text-baby-red border border-baby-red/20 px-2 py-1.5 rounded-sm">
          {error}
        </div>
      )}

      <AnimatePresence>
        {scan && (
          <motion.div
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="space-y-2"
          >
            <div className="flex items-center justify-between text-[9px] text-baby-dim">
              <span>
                {scan.results.length} folder{scan.results.length !== 1 ? 's' : ''} ≥{' '}
                {fmtBytes(scan.min_size_bytes)}
              </span>
              <span className="tabular-nums">{scan.scan_duration_seconds}s</span>
            </div>
            {scan.results.length === 0 ? (
              <div className="text-[10px] text-baby-dim tracking-widest text-center py-4">
                NO LARGE FOLDERS FOUND
              </div>
            ) : (
              <div className="max-h-56 overflow-auto">
                {scan.results.map((f) => (
                  <HugeFolderRow key={f.path} folder={f} />
                ))}
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

// ── Duplicate Files ───────────────────────────────────────────────────────────

function DuplicateGroupRow({ group }: { group: DuplicateGroup }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className="border-b border-baby-border/30 last:border-0 py-2">
      <button
        className="w-full flex items-center justify-between text-left gap-3 group"
        onClick={() => setExpanded((v) => !v)}
      >
        <div className="min-w-0 flex-1">
          <div className="text-[11px] text-baby-text">
            {group.files.length} copies · {fmtBytes(group.size_bytes)} each
          </div>
          <div className="text-[9px] text-baby-dim truncate">{basename(group.files[0])}</div>
        </div>
        <div className="shrink-0 text-right">
          <div className="text-[11px] text-baby-amber tabular-nums">
            {fmtBytes(group.total_wasted_bytes)} wasted
          </div>
          <div className="text-[9px] text-baby-dim">{expanded ? '▲' : '▼'}</div>
        </div>
      </button>
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden"
          >
            <div className="pt-1.5 space-y-0.5">
              {group.files.map((f) => (
                <div key={f} className="text-[9px] text-baby-dim truncate pl-2 border-l border-baby-border">
                  {f}
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

function DuplicatesPanel() {
  const { scan, loading, error, run, reset } = useDuplicateScan()
  const [path, setPath]       = useState('~/Downloads')
  const [minMb, setMinMb]     = useState(1.0)

  return (
    <div className="baby-card space-y-3">
      <div className="flex items-center justify-between">
        <div className="baby-label">DUPLICATE FILES</div>
        <span className="text-[9px] text-baby-dim tracking-widest">ANALYSIS ONLY · NO DELETION</span>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div>
          <div className="text-[9px] text-baby-dim mb-1 tracking-widest">PATH</div>
          <input
            value={path}
            onChange={(e) => setPath(e.target.value)}
            className="w-full bg-baby-muted border border-baby-border rounded-sm px-2 py-1 text-[11px] text-baby-text focus:outline-none focus:border-baby-accent/40"
          />
        </div>
        <div>
          <div className="text-[9px] text-baby-dim mb-1 tracking-widest">MIN SIZE (MB)</div>
          <input
            type="number"
            min={0} step={0.5}
            value={minMb}
            onChange={(e) => setMinMb(parseFloat(e.target.value) || 1)}
            className="w-full bg-baby-muted border border-baby-border rounded-sm px-2 py-1 text-[11px] text-baby-text focus:outline-none focus:border-baby-accent/40"
          />
        </div>
      </div>

      <div className="flex gap-2">
        <button
          className="baby-btn flex-1 text-center"
          disabled={loading}
          onClick={() => run({ path, min_size_mb: minMb })}
        >
          {loading ? 'SCANNING...' : 'SCAN'}
        </button>
        {scan && (
          <button className="baby-btn" onClick={reset}>CLEAR</button>
        )}
      </div>

      {error && (
        <div className="text-[10px] text-baby-red border border-baby-red/20 px-2 py-1.5 rounded-sm">
          {error}
        </div>
      )}

      <AnimatePresence>
        {scan && (
          <motion.div
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="space-y-2"
          >
            <div className="flex items-center justify-between text-[9px] text-baby-dim">
              <span>
                {scan.files_scanned} files scanned · {scan.groups.length} duplicate group{scan.groups.length !== 1 ? 's' : ''}
              </span>
              <span className="tabular-nums">{scan.scan_duration_seconds}s</span>
            </div>
            {scan.total_wasted_bytes > 0 && (
              <div className="text-[10px] border border-baby-amber/20 px-2 py-1.5 rounded-sm">
                <span className="text-baby-dim">Total wasted: </span>
                <span className="text-baby-amber">{fmtBytes(scan.total_wasted_bytes)}</span>
              </div>
            )}
            {scan.groups.length === 0 ? (
              <div className="text-[10px] text-baby-dim tracking-widest text-center py-4">
                NO DUPLICATES FOUND
              </div>
            ) : (
              <div className="max-h-64 overflow-auto">
                {scan.groups.map((g, i) => (
                  <DuplicateGroupRow key={i} group={g} />
                ))}
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

// ── Export ────────────────────────────────────────────────────────────────────

export default function DiscoveryPanel() {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
      <HugeFoldersPanel />
      <DuplicatesPanel />
    </div>
  )
}
