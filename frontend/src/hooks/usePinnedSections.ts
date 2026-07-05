import { useState, useCallback } from 'react'

const LS_KEY = 'baby_pinned_sections'

function load(): string[] {
  try { return JSON.parse(localStorage.getItem(LS_KEY) ?? '[]') } catch { return [] }
}

export function usePinnedSections() {
  const [pinned, setPinned] = useState<string[]>(load)

  const toggle = useCallback((id: string) => {
    setPinned(prev => {
      const next = prev.includes(id) ? prev.filter(x => x !== id) : [id, ...prev]
      localStorage.setItem(LS_KEY, JSON.stringify(next))
      return next
    })
  }, [])

  return {
    pinned,
    toggle,
    isPinned: (id: string) => pinned.includes(id),
  }
}
