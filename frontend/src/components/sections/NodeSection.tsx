import type { NodeSnapshot, ToolInfo } from '@/types/devenv'
import SectionWrapper from './SectionWrapper'
import FetchErrorCard from '@/components/ui/FetchErrorCard'

interface Props {
  data: NodeSnapshot | undefined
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

export default function NodeSection({ data, loading, fetchError, isPinned, onPin }: Props) {
  const toolStatus = data?.tool.status ?? 'unavailable'

  return (
    <SectionWrapper id="node" title="Node / npm" status={toolStatus} delay={0.22} isPinned={isPinned} onPin={onPin}>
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
          <ToolRow label="node" info={data.tool} />
          <ToolRow label="nvm"  info={data.nvm}  />
          <ToolRow label="npm"  info={data.npm}  />
          {data.npm_cache_dir && (
            <div className="pt-2 mt-1 border-t border-baby-border/40">
              <div className="flex items-start gap-3 py-1.5 text-[11px]">
                <span className="text-baby-dim tracking-widest uppercase w-14 shrink-0">npm ↳</span>
                <span className="text-baby-dim opacity-70 break-all">{data.npm_cache_dir}</span>
              </div>
            </div>
          )}
        </div>
      )}
    </SectionWrapper>
  )
}
