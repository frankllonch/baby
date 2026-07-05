interface Props {
  error: string
  hint?: string
}

export default function FetchErrorCard({ error, hint }: Props) {
  const isNetworkError = error.toLowerCase().includes('failed to fetch') ||
                         error.toLowerCase().includes('networkerror') ||
                         error.toLowerCase().includes('econnrefused')
  return (
    <div className="baby-card space-y-1">
      <div className="text-[10px] text-baby-red">
        {isNetworkError ? 'Cannot reach backend' : 'Load error'}
      </div>
      <div className="text-[9px] text-baby-dim font-mono">{error}</div>
      {isNetworkError && (
        <div className="text-[9px] text-baby-dim/60 pt-1">
          Make sure baby is running:{' '}
          <span className="text-baby-amber font-mono">./scripts/dev.sh</span>
        </div>
      )}
      {hint && !isNetworkError && (
        <div className="text-[9px] text-baby-dim/60 pt-1">{hint}</div>
      )}
    </div>
  )
}
