import { useEffect, useRef } from 'react'
import { config } from '@/config'

interface Options {
  onMessage: (data: unknown) => void
  onConnect?: () => void
  onDisconnect?: () => void
}

export function useWebSocket(url: string, opts: Options) {
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const optsRef = useRef(opts)
  optsRef.current = opts

  useEffect(() => {
    let active = true

    function connect() {
      if (!active) return
      const ws = new WebSocket(url)
      wsRef.current = ws

      ws.onopen = () => optsRef.current.onConnect?.()

      ws.onmessage = (event) => {
        try {
          optsRef.current.onMessage(JSON.parse(event.data as string))
        } catch {}
      }

      ws.onclose = () => {
        optsRef.current.onDisconnect?.()
        if (active) reconnectRef.current = setTimeout(connect, config.ws.reconnectDelayMs)
      }

      ws.onerror = () => ws.close()
    }

    connect()

    return () => {
      active = false
      if (reconnectRef.current) clearTimeout(reconnectRef.current)
      wsRef.current?.close()
    }
  }, [url])
}
