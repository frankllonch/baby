import { useCallback, useEffect, useState } from 'react'
import { api } from '@/lib/api'
import type {
  AIAuditRecord,
  ChatRequest,
  ChatResponse,
  MemoryData,
  ProviderInfo,
  ToolName,
  ToolStatus,
} from '@/types/ai'

// ── Provider + tool discovery ─────────────────────────────────────────────────

export function useProviders() {
  const [providers, setProviders] = useState<ProviderInfo[]>([])
  const [loading, setLoading]     = useState(true)

  const load = useCallback(async () => {
    try {
      const data = await api.get<ProviderInfo[]>('/api/ai/providers')
      setProviders(data)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  return { providers, loading, refresh: load }
}

export function useToolStatuses() {
  const [tools, setTools]     = useState<ToolStatus[]>([])
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    try {
      const data = await api.get<ToolStatus[]>('/api/ai/tools')
      setTools(data)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  return { tools, loading, refresh: load }
}

// ── Chat ──────────────────────────────────────────────────────────────────────

export type ChatState =
  | { phase: 'idle' }
  | { phase: 'running' }
  | { phase: 'result'; response: ChatResponse }
  | { phase: 'error'; message: string }

export function useChat() {
  const [state, setState] = useState<ChatState>({ phase: 'idle' })

  const submit = useCallback(async (req: ChatRequest) => {
    setState({ phase: 'running' })
    try {
      const resp = await api.post<ChatResponse>('/api/ai/chat', req)
      setState({ phase: 'result', response: resp })
    } catch (e: any) {
      setState({ phase: 'error', message: e?.message ?? String(e) })
    }
  }, [])

  const reset = useCallback(() => setState({ phase: 'idle' }), [])

  return { state, submit, reset }
}

// ── Audit ─────────────────────────────────────────────────────────────────────

export function useAIAudit() {
  const [records, setRecords] = useState<AIAuditRecord[]>([])

  const load = useCallback(async () => {
    try {
      const data = await api.get<AIAuditRecord[]>('/api/ai/audit?limit=30')
      setRecords(data)
    } catch {}
  }, [])

  useEffect(() => { load() }, [load])

  return { records, refresh: load }
}

// ── Memory ────────────────────────────────────────────────────────────────────

export function useMemory() {
  const [memory, setMemory]   = useState<MemoryData | null>(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    try {
      const data = await api.get<MemoryData>('/api/ai/memory')
      setMemory(data)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  return { memory, loading, refresh: load }
}
