import type { GitRepoInfo, GitSnapshot } from '@/types/devenv'
import SectionWrapper from './SectionWrapper'
import FetchErrorCard from '@/components/ui/FetchErrorCard'

interface Props {
  data: GitSnapshot | undefined
  loading: boolean
  fetchError?: string | null
  isPinned?: boolean
  onPin?: () => void
}

function RepoBadge({ count, label, color }: { count: number; label: string; color: string }) {
  if (!count) return null
  return (
    <span className={`text-[9px] tracking-widest px-1.5 py-0.5 border rounded-sm ${color}`}>
      {count} {label}
    </span>
  )
}

function RepoRow({ repo }: { repo: GitRepoInfo }) {
  const clean = repo.uncommitted_count === 0 && repo.ahead === 0 && repo.behind === 0
  return (
    <div className="flex items-center gap-3 py-2 border-b border-baby-border/30 last:border-0 text-[11px]">
      <span
        className={`w-1.5 h-1.5 rounded-full shrink-0 ${clean ? 'bg-baby-green' : 'bg-baby-amber'}`}
      />
      <span className="text-baby-text font-medium w-36 shrink-0 truncate">{repo.name}</span>
      <span className="text-baby-dim tabular-nums truncate flex-1">
        {repo.branch ?? 'unknown branch'}
      </span>
      <div className="flex gap-1.5 items-center shrink-0 flex-wrap justify-end">
        <RepoBadge
          count={repo.uncommitted_count}
          label="uncommitted"
          color="border-baby-amber/40 text-baby-amber"
        />
        <RepoBadge
          count={repo.ahead}
          label="ahead"
          color="border-baby-blue/40 text-baby-blue"
        />
        <RepoBadge
          count={repo.behind}
          label="behind"
          color="border-baby-red/40 text-baby-red"
        />
        {clean && (
          <span className="text-[9px] text-baby-dim tracking-widest">clean</span>
        )}
      </div>
    </div>
  )
}

export default function GitSection({ data, loading, fetchError, isPinned, onPin }: Props) {
  const status = data?.tool.status ?? 'unavailable'

  return (
    <SectionWrapper id="git" title="Git Repositories" status={status} delay={0.25} isPinned={isPinned} onPin={onPin}>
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
          <span className="text-baby-dim text-[10px] tracking-widest">GIT UNAVAILABLE</span>
          {data.tool.reason && (
            <span className="text-[10px] text-baby-dim opacity-60">— {data.tool.reason}</span>
          )}
        </div>
      )}

      {data && data.tool.status !== 'unavailable' && (
        <div className="space-y-3">
          <div className="grid grid-cols-2 lg:grid-cols-3 gap-3">
            <div className="baby-card">
              <div className="baby-label">REPOS FOUND</div>
              <div className="baby-value mt-1">{data.repos.length}</div>
            </div>
            <div className="baby-card">
              <div className="baby-label">WITH CHANGES</div>
              <div className="baby-value mt-1">
                {data.repos.filter((r) => r.uncommitted_count > 0).length}
              </div>
            </div>
            <div className="baby-card hidden lg:block">
              <div className="baby-label">AHEAD/BEHIND</div>
              <div className="baby-value mt-1">
                {data.repos.filter((r) => r.ahead > 0 || r.behind > 0).length}
              </div>
            </div>
          </div>

          {data.repos.length > 0 && (
            <div className="baby-card">
              <div className="baby-label mb-3">REPOSITORIES</div>
              <div className="max-h-72 overflow-auto">
                {data.repos.map((repo) => (
                  <RepoRow key={repo.path} repo={repo} />
                ))}
              </div>
              {data.scan_paths.length > 0 && (
                <div className="mt-3 pt-2 border-t border-baby-border/30">
                  <span className="text-[9px] text-baby-dim tracking-widest">
                    SCANNED: {data.scan_paths.join('  ·  ')}
                  </span>
                </div>
              )}
            </div>
          )}

          {data.repos.length === 0 && (
            <div className="baby-card py-6 text-center text-baby-dim text-[10px] tracking-widest">
              NO GIT REPOSITORIES FOUND IN SCAN PATHS
            </div>
          )}
        </div>
      )}
    </SectionWrapper>
  )
}
