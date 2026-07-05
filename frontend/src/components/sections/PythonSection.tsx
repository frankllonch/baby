import type { PythonSnapshot, ToolInfo } from '@/types/devenv'
import SectionWrapper from './SectionWrapper'
import FetchErrorCard from '@/components/ui/FetchErrorCard'

interface Props {
  data: PythonSnapshot | undefined
  loading: boolean
  fetchError?: string | null
  isPinned?: boolean
  onPin?: () => void
}

function ToolRow({ label, info }: { label: string; info: ToolInfo }) {
  const dot =
    info.status === 'available'   ? 'bg-baby-green' :
    info.status === 'degraded'    ? 'bg-baby-amber' :
    'bg-baby-muted'

  return (
    <div className="flex items-center gap-3 py-2 border-b border-baby-border/30 last:border-0 text-[11px]">
      <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${dot}`} />
      <span className="text-baby-dim tracking-widest uppercase w-14 shrink-0">{label}</span>
      {info.version ? (
        <span className="text-baby-text tabular-nums">{info.version}</span>
      ) : (
        <span className="text-baby-dim opacity-50">{info.reason ?? 'unavailable'}</span>
      )}
    </div>
  )
}

function CacheRow({ label, path }: { label: string; path: string | null }) {
  if (!path) return null
  return (
    <div className="flex items-start gap-3 py-1.5 text-[11px]">
      <span className="text-baby-dim tracking-widest uppercase w-14 shrink-0">{label}</span>
      <span className="text-baby-dim opacity-70 break-all">{path}</span>
    </div>
  )
}

export default function PythonSection({ data, loading, fetchError, isPinned, onPin }: Props) {
  const toolStatus = data?.tool.status ?? 'unavailable'

  return (
    <SectionWrapper id="python" title="Python / uv / pip" status={toolStatus} delay={0.2} isPinned={isPinned} onPin={onPin}>
      {loading && !data && (
        <div className="baby-card text-baby-dim text-[10px] tracking-widest animate-pulse">
          LOADING...
        </div>
      )}

      {!loading && fetchError && !data && (
        <FetchErrorCard error={fetchError} />
      )}

      {data && (
        <div className="baby-card space-y-0">
          <ToolRow label="python" info={data.tool}  />
          <ToolRow label="pyenv"  info={data.pyenv} />
          <ToolRow label="uv"     info={data.uv}    />
          <ToolRow label="pip"    info={data.pip}   />
          {(data.pip_cache_dir || data.uv_cache_dir) && (
            <div className="pt-2 mt-1 border-t border-baby-border/40 space-y-0">
              <CacheRow label="pip ↳"  path={data.pip_cache_dir} />
              <CacheRow label="uv ↳"   path={data.uv_cache_dir}  />
            </div>
          )}
        </div>
      )}
    </SectionWrapper>
  )
}
