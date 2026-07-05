import { useState, useCallback, useEffect } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import SectionWrapper from './SectionWrapper'
import ModelSelector from '@/components/ai/ModelSelector'
import ToolGrid from '@/components/ai/ToolGrid'
import TaskInput from '@/components/ai/TaskInput'
import ActionTrace from '@/components/ai/ActionTrace'
import ResponsePanel from '@/components/ai/ResponsePanel'
import MailSummary from '@/components/ai/MailSummary'
import {
  useProviders,
  useToolStatuses,
  useChat,
  useAIAudit,
  useMemory,
} from '@/hooks/useAI'
import { useRuntimePrefs } from '@/hooks/useRuntimePrefs'
import type { ToolName } from '@/types/ai'

interface PinProps { isPinned?: boolean; onPin?: () => void }

export default function AISection({ isPinned, onPin }: PinProps = {}) {
  const { providers, loading: loadingProviders } = useProviders()
  const { tools,    loading: loadingTools }       = useToolStatuses()
  const { state: chatState, submit, reset }       = useChat()
  const { records: auditRecords, refresh: refreshAudit } = useAIAudit()
  const { memory }                               = useMemory()
  const { prefs, loading: loadingPrefs, update: updatePrefs } = useRuntimePrefs()

  // Selection state — seeded from persisted prefs (backend + localStorage fallback)
  const [selectedProvider, setSelectedProvider] = useState('ollama')
  const [selectedModel, setSelectedModel]       = useState('')
  const [selectedTools, setSelectedTools]       = useState<ToolName[]>(['system'])
  const [task, setTask]                         = useState('')

  // Expand/collapse sub-panels
  const [showAudit, setShowAudit]   = useState(false)
  const [showMemory, setShowMemory] = useState(false)
  const [prefsSeeded, setPrefsSeeded] = useState(false)

  // Seed from backend prefs once loaded
  useEffect(() => {
    if (loadingPrefs || prefsSeeded) return
    setSelectedProvider(prefs.selected_provider || 'ollama')
    setSelectedModel(prefs.selected_model || '')
    setPrefsSeeded(true)
  }, [loadingPrefs, prefs, prefsSeeded])

  // Validate persisted model still exists once providers load
  useEffect(() => {
    if (loadingProviders || !selectedModel) return
    const allModels = providers.flatMap(p => p.models.map(m => m.id))
    if (!allModels.includes(selectedModel)) {
      setSelectedModel('')
      updatePrefs(selectedProvider, '')
    }
  }, [loadingProviders, providers, selectedModel, selectedProvider, updatePrefs])

  const handleSelectModel = useCallback((provider: string, model: string) => {
    setSelectedProvider(provider)
    setSelectedModel(model)
    updatePrefs(provider, model)
  }, [updatePrefs])

  const toggleTool = useCallback((name: ToolName) => {
    setSelectedTools(prev =>
      prev.includes(name) ? prev.filter(t => t !== name) : [...prev, name]
    )
  }, [])

  const canRun =
    chatState.phase !== 'running' &&
    task.trim().length > 0 &&
    selectedModel.length > 0

  const handleSubmit = useCallback(() => {
    if (!canRun) return
    submit({
      task: task.trim(),
      tools: selectedTools,
      provider: selectedProvider,
      model: selectedModel,
    }).then(() => refreshAudit())
  }, [canRun, task, selectedTools, selectedProvider, selectedModel, submit, refreshAudit])

  const handleReset = useCallback(() => {
    reset()
    setTask('')
  }, [reset])

  const response = chatState.phase === 'result' ? chatState.response : null
  const chatError = chatState.phase === 'error' ? chatState.message : null

  return (
    <SectionWrapper id="ai" title="AI" delay={0.5} isPinned={isPinned} onPin={onPin}>
      <div className="space-y-4">

        {/* ── Mail (first) ──────────────────────────────────────────────────── */}
        <MailSummary provider={selectedProvider} model={selectedModel} />

        {/* ── Model selector (always visible) ──────────────────────────── */}
        <div className="baby-card space-y-3">
          <span className="baby-label">Local AI</span>
          <ModelSelector
            providers={providers}
            loading={loadingProviders}
            selectedProvider={selectedProvider}
            selectedModel={selectedModel}
            onSelect={handleSelectModel}
          />
        </div>

        {/* ── Task runner ─────────────────────────────────────────────────── */}
        <div className="baby-card space-y-3">
          <span className="baby-label">Task Runner</span>

          {/* Tool selection */}
          <div className="space-y-1">
            <span className="text-[8px] text-white/40 tracking-widest uppercase">
              Context tools — select which to include
            </span>
            <ToolGrid
              tools={tools}
              loading={loadingTools}
              selectedTools={selectedTools}
              onToggle={toggleTool}
            />
          </div>

          {/* Task input */}
          <TaskInput
            value={task}
            onChange={setTask}
            onSubmit={handleSubmit}
            disabled={chatState.phase === 'running'}
          />

          {/* Run button */}
          <div className="flex items-center gap-3">
            <button
              onClick={handleSubmit}
              disabled={!canRun}
              className="baby-btn"
            >
              {chatState.phase === 'running' ? 'RUNNING...' : 'RUN'}
            </button>
            {selectedModel && (
              <span className="text-[9px] text-white/40 truncate">
                {selectedProvider} / {selectedModel}
                {selectedTools.length > 0 && ` · ${selectedTools.join(', ')}`}
              </span>
            )}
          </div>

          {/* Tool trace */}
          <ActionTrace
            calls={response?.tool_calls ?? []}
            running={chatState.phase === 'running'}
          />

          {/* Response */}
          <ResponsePanel
            response={response}
            error={chatError}
            onReset={handleReset}
          />
        </div>

        {/* ── Memory summary ────────────────────────────────────────────────── */}
        {memory && (
          <div className="baby-card space-y-2">
            <button
              onClick={() => setShowMemory(m => !m)}
              className="w-full flex items-center gap-2 cursor-pointer"
            >
              <span className="baby-label">Local Memory</span>
              <span className="text-[8px] text-white/40 ml-auto">
                {showMemory ? '▲' : '▼'}
              </span>
            </button>
            <AnimatePresence initial={false}>
              {showMemory && (
                <motion.div
                  key="memory"
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.2 }}
                  className="grid grid-cols-2 gap-x-6 gap-y-1 text-[9px] pt-1"
                >
                  {[
                    ['Languages', memory.preferred_languages.join(', ')],
                    ['Tools', memory.favorite_tools.join(', ')],
                    ['Hours', memory.working_hours],
                    ['Recent tasks', memory.recent_tasks.slice(0, 3).join(' · ')],
                  ].map(([label, val]) => val ? (
                    <div key={label} className="flex gap-2">
                      <span className="text-white/50 shrink-0">{label}:</span>
                      <span className="text-white/60 truncate">{val}</span>
                    </div>
                  ) : null)}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}

        {/* ── AI Audit log ──────────────────────────────────────────────────── */}
        <div className="baby-card space-y-2">
          <button
            onClick={() => { setShowAudit(a => !a); if (!showAudit) refreshAudit() }}
            className="w-full flex items-center gap-2 cursor-pointer"
          >
            <span className="baby-label">AI Audit Log</span>
            <span className="text-[8px] text-white/40 ml-auto">
              {auditRecords.length} records {showAudit ? '▲' : '▼'}
            </span>
          </button>
          <AnimatePresence initial={false}>
            {showAudit && (
              <motion.div
                key="audit"
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                transition={{ duration: 0.2 }}
              >
                {auditRecords.length === 0 ? (
                  <div className="text-[9px] text-white/30 py-1">No AI tasks run yet.</div>
                ) : (
                  <div className="space-y-0.5">
                    {auditRecords.slice(0, 10).map(r => (
                      <div
                        key={r.id}
                        className="flex items-start gap-2 py-1 border-b border-baby-border/20 last:border-0"
                      >
                        <span className={[
                          'w-1.5 h-1.5 rounded-full mt-0.5 shrink-0',
                          r.success ? 'bg-baby-green' : 'bg-baby-red',
                        ].join(' ')} />
                        <div className="flex-1 min-w-0">
                          <div className="text-[9px] text-baby-text truncate">{r.task}</div>
                          <div className="text-[8px] text-white/40">
                            {r.provider}/{r.model}
                            {r.tools_used.length > 0 && ` · ${r.tools_used.join(', ')}`}
                          </div>
                        </div>
                        <span className="text-[8px] text-white/30 shrink-0">
                          {r.duration_ms < 1000 ? `${r.duration_ms}ms` : `${(r.duration_ms / 1000).toFixed(1)}s`}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>

      </div>
    </SectionWrapper>
  )
}
