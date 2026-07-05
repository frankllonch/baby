import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '@/lib/api'
import type { DevenvSnapshot } from '@/types/devenv'

const POLL_MS = 30_000

export interface DevenvState {
  data: DevenvSnapshot | null
  loading: boolean
  error: string | null
  refresh: () => void
}

export function useDevenv(): DevenvState {
  const [data, setData]       = useState<DevenvSnapshot | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState<string | null>(null)
  const cancelRef             = useRef(false)

  const load = useCallback(async () => {
    try {
      const json = await api.get<DevenvSnapshot>('/api/devenv/snapshot')
      if (!cancelRef.current) {
        setData(json)
        setError(null)
      }
    } catch (err) {
      if (!cancelRef.current) setError(String(err))
    } finally {
      if (!cancelRef.current) setLoading(false)
    }
  }, [])

  useEffect(() => {
    cancelRef.current = false
    load()
    const id = setInterval(load, POLL_MS)
    return () => {
      cancelRef.current = true
      clearInterval(id)
    }
  }, [load])

  return { data, loading, error, refresh: load }
}
