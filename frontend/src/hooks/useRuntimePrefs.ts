import { useCallback, useEffect, useState } from 'react'
import { api } from '@/lib/api'

export interface RuntimePrefs {
  selected_provider: string
  selected_model: string
  default_provider: string | null
  updated_at: string
}

interface State {
  prefs: RuntimePrefs | null
  loading: boolean
  error: string | null
}

const DEFAULT: RuntimePrefs = {
  selected_provider: 'ollama',
  selected_model: '',
  default_provider: null,
  updated_at: new Date().toISOString(),
}

export function useRuntimePrefs() {
  const [state, setState] = useState<State>({ prefs: null, loading: true, error: null })

  const load = useCallback(async () => {
    try {
      const data = await api.get<RuntimePrefs>('/api/runtime/prefs')
      setState({ prefs: data, loading: false, error: null })
    } catch (e: any) {
      // Fall back to localStorage values so the UI still works without backend
      setState({
        prefs: {
          selected_provider: localStorage.getItem('baby_provider') ?? DEFAULT.selected_provider,
          selected_model:    localStorage.getItem('baby_model')    ?? DEFAULT.selected_model,
          default_provider:  null,
          updated_at:        DEFAULT.updated_at,
        },
        loading: false,
        error: String(e),
      })
    }
  }, [])

  useEffect(() => { load() }, [load])

  const update = useCallback(async (provider: string, model: string) => {
    // Optimistic local update
    setState(s => ({
      ...s,
      prefs: s.prefs ? { ...s.prefs, selected_provider: provider, selected_model: model } : null,
    }))
    // Keep localStorage in sync as a fallback
    localStorage.setItem('baby_provider', provider)
    localStorage.setItem('baby_model', model)
    // Persist to backend
    try {
      const updated = await api.put<RuntimePrefs>('/api/runtime/prefs', {
        selected_provider: provider,
        selected_model: model,
      })
      setState({ prefs: updated, loading: false, error: null })
    } catch (e: any) {
      // Non-fatal — localStorage already has it
    }
  }, [])

  return {
    prefs:   state.prefs ?? DEFAULT,
    loading: state.loading,
    error:   state.error,
    update,
    reload:  load,
  }
}
