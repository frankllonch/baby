import type { ProviderInfo } from '@/types/ai'

const PROVIDER_HELP: Record<string, string> = {
  ollama:   'ollama serve',
  lmstudio: 'Open LM Studio → Local Server tab → Start Server',
}

interface Props {
  providers: ProviderInfo[]
  loading: boolean
  selectedProvider: string
  selectedModel: string
  onSelect: (provider: string, model: string) => void
}

export default function ModelSelector({
  providers,
  loading,
  selectedProvider,
  selectedModel,
  onSelect,
}: Props) {
  if (loading) {
    return (
      <div className="text-[9px] text-baby-dim/50 animate-pulse tracking-widest">
        PROBING LOCAL PROVIDERS...
      </div>
    )
  }

  const available = providers.filter((p) => p.available)
  const unavailable = providers.filter((p) => !p.available)

  if (available.length === 0) {
    return (
      <div className="border border-baby-border/40 rounded-sm p-3 space-y-2">
        <div className="text-[9px] tracking-widest text-baby-red uppercase">No local AI available</div>
        <p className="text-[9px] text-baby-dim leading-relaxed">
          Start a local model server to use the AI task runner and mail classification.
        </p>
        <div className="space-y-1.5 pt-1">
          {unavailable.map((p) => (
            <div key={p.name} className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-baby-muted shrink-0" />
              <span className="text-[9px] text-baby-dim/60 uppercase tracking-widest w-20 shrink-0">
                {p.name}
              </span>
              <span className="text-[9px] text-baby-amber font-mono">
                {PROVIDER_HELP[p.name] ?? 'unavailable'}
              </span>
            </div>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      {/* Currently selected */}
      {selectedModel && (
        <div className="flex items-center gap-2 text-[9px]">
          <span className="w-1.5 h-1.5 rounded-full bg-baby-green shrink-0" />
          <span className="text-baby-dim tracking-widest">Using</span>
          <span className="text-baby-text font-mono">{selectedProvider} / {selectedModel}</span>
        </div>
      )}
      {!selectedModel && (
        <div className="text-[9px] text-baby-amber tracking-widest">
          ↓ Select a model below to enable the task runner
        </div>
      )}

      {/* Provider + model list */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {available.map((p) => (
          <div key={p.name} className="border border-baby-border/40 rounded-sm p-2 space-y-1">
            <div className="flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-baby-green shrink-0" />
              <span className="text-[9px] tracking-widest text-baby-text uppercase">{p.name}</span>
              <span className="text-[8px] text-baby-dim/40 ml-auto">{p.models.length} model{p.models.length !== 1 ? 's' : ''}</span>
            </div>
            {p.models.length === 0 && (
              <p className="text-[9px] text-baby-dim pl-3">No models loaded in {p.name}</p>
            )}
            {p.models.map((m) => {
              const active = selectedProvider === p.name && selectedModel === m.id
              return (
                <button
                  key={m.id}
                  onClick={() => onSelect(p.name, m.id)}
                  className={[
                    'w-full text-left cursor-pointer pl-3 py-0.5 rounded-sm transition-colors',
                    active ? 'bg-baby-muted' : 'hover:bg-baby-muted/50',
                  ].join(' ')}
                >
                  <div className="flex items-center gap-2">
                    <span className={[
                      'w-1.5 h-1.5 rounded-full shrink-0',
                      active ? 'bg-baby-accent' : 'bg-baby-border',
                    ].join(' ')} />
                    <span className={`text-[9px] font-mono truncate ${active ? 'text-baby-text' : 'text-baby-dim'}`}>
                      {m.name}
                    </span>
                    {m.quantization && (
                      <span className="text-[8px] text-baby-dim/40 ml-auto shrink-0">{m.quantization}</span>
                    )}
                  </div>
                </button>
              )
            })}
          </div>
        ))}

        {/* Unavailable providers (dim, with help) */}
        {unavailable.map((p) => (
          <div key={p.name} className="border border-baby-border/20 rounded-sm p-2 opacity-40">
            <div className="flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-baby-muted shrink-0" />
              <span className="text-[9px] tracking-widest text-baby-dim uppercase">{p.name}</span>
            </div>
            <p className="text-[8px] text-baby-dim pl-3 mt-0.5">
              {PROVIDER_HELP[p.name] ?? 'Start server to enable'}
            </p>
          </div>
        ))}
      </div>
    </div>
  )
}
