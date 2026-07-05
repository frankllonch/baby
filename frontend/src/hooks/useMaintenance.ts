import { useCallback, useEffect, useState } from 'react'
import { api } from '@/lib/api'
import type {
  AuditRecord,
  DuplicateScan,
  ExecutionResult,
  HugeFolderScan,
  MaintenanceCapability,
  ActionPreview,
} from '@/types/maintenance'

export function useMaintenanceCapabilities() {
  const [capabilities, setCapabilities] = useState<MaintenanceCapability[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const data = await api.get<MaintenanceCapability[]>('/api/maintenance/capabilities')
      setCapabilities(data)
      setError(null)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])
  return { capabilities, loading, error, refresh: load }
}

export function useAuditLog(refreshKey: number) {
  const [records, setRecords] = useState<AuditRecord[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get<AuditRecord[]>('/api/maintenance/audit?limit=30')
      .then(setRecords)
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [refreshKey])

  return { records, loading }
}

export function useHugeFolderScan() {
  const [scan, setScan] = useState<HugeFolderScan | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const run = useCallback(async (opts: {
    path: string
    min_size_gb: number
    max_depth: number
  }) => {
    setLoading(true)
    setError(null)
    try {
      const data = await api.post<HugeFolderScan>('/api/maintenance/scan/huge-folders', opts)
      setScan(data)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
    }
  }, [])

  const reset = useCallback(() => { setScan(null); setError(null) }, [])
  return { scan, loading, error, run, reset }
}

export function useDuplicateScan() {
  const [scan, setScan] = useState<DuplicateScan | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const run = useCallback(async (opts: { path: string; min_size_mb: number }) => {
    setLoading(true)
    setError(null)
    try {
      const data = await api.post<DuplicateScan>('/api/maintenance/scan/duplicates', opts)
      setScan(data)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
    }
  }, [])

  const reset = useCallback(() => { setScan(null); setError(null) }, [])
  return { scan, loading, error, run, reset }
}

// Inline action state — used directly within ActionCard
export async function fetchPreview(actionId: string): Promise<ActionPreview> {
  return api.get<ActionPreview>(`/api/maintenance/${actionId}/preview`)
}

export async function executeAction(actionId: string): Promise<ExecutionResult> {
  return api.post<ExecutionResult>(`/api/maintenance/${actionId}/execute`, { confirmed: true })
}
