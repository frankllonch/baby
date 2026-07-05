import type { ModelInfo, ProviderInfo } from '@/types/ai'

function fmtBytes(b: number | null): string {
  if (b == null) return ''
  if (b >= 1e9) return ` ${(b / 1e9).toFixed(1)}B`
  if (b >= 1e6) return ` ${(b / 1e6).toFixed(0)}M`
  return ''
}

function ModelRow({ m }: { m: ModelInfo }) {
  return (
    <div className="flex items-center gap-2 py-0.5 pl-3 border-l border-baby-border/40">
      <span className="text-[9px] text-baby-dim font-mono">{m.name}</span>
      {m.family && (
        <span className="text-[8px] text-baby-dim/50">{m.family}</span>
      )}
      {m.quantization && (
        <span className="text-[8px] text-baby-dim/50 ml-auto">{m.quantization}</span>
      )}
      {m.size_bytes && (
        <span className="text-[8px] text-baby-dim/40">{fmtBytes(m.size_bytes)}</span>
      )}
    </div>
  )
}

function ProviderCard({ p, selectedModel, onSelectModel }: {
  p: ProviderInfo
  selectedModel: string
  onSelectModel: (model: string) => void
}) {
  return (
    <div className={[
      'border rounded-sm p-3 space-y-2',
      p.available ? 'border-baby-border' : 'border-baby-border/30 opacity-50',
    ].join(' ')}>
      <div className="flex items-center gap-2">
        <span className={[
          'w-1.5 h-1.5 rounded-full shrink-0',
          p.available ? 'bg-baby-green' : 'bg-baby-muted',
        ].join(' ')} />
        <span className="text-[10px] tracking-widest text-baby-text uppercase">{p.name}</span>
        <span className="text-[9px] text-baby-dim ml-auto">{p.base_url}</span>
      </div>

      {p.available && p.models.length > 0 ? (
        <div className="space-y-0.5">
          {p.models.map((m) => (
            <button
              key={m.id}
              onClick={() => onSelectModel(m.id)}
              className={[
                'w-full text-left cursor-pointer',
                selectedModel === m.id ? 'opacity-100' : 'opacity-60 hover:opacity-80',
              ].join(' ')}
            >
              <div className={[
                'flex items-center gap-2 py-0.5 pl-3 border-l transition-colors',
                selectedModel === m.id ? 'border-baby-accent' : 'border-baby-border/40',
              ].join(' ')}>
                <span className="text-[9px] text-baby-text font-mono">{m.name}</span>
                {m.family && <span className="text-[8px] text-baby-dim/50">{m.family}</span>}
                {m.quantization && (
                  <span className="text-[8px] text-baby-dim/50 ml-auto">{m.quantization}</span>
                )}
              </div>
            </button>
          ))}
        </div>
      ) : p.available ? (
        <p className="text-[9px] text-baby-dim pl-3">No models loaded</p>
      ) : (
        <p className="text-[9px] text-baby-dim pl-3">{p.reason ?? 'unreachable'}</p>
      )}
    </div>
  )
}

interface Props {
  providers: ProviderInfo[]
  loading: boolean
  selectedProvider: string
  selectedModel: string
  onSelect: (provider: string, model: string) => void
}

export default function ProviderStatus({
  providers,
  loading,
  selectedProvider,
  selectedModel,
  onSelect,
}: Props) {
  if (loading) {
    return (
      <div className="text-[9px] text-baby-dim tracking-widest animate-pulse">
        PROBING PROVIDERS...
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
      {providers.map((p) => (
        <ProviderCard
          key={p.name}
          p={p}
          selectedModel={p.name === selectedProvider ? selectedModel : ''}
          onSelectModel={(model) => onSelect(p.name, model)}
        />
      ))}
    </div>
  )
}
