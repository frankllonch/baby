import { config } from '@/config'
import { ApiError } from '@/lib/errors'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${config.apiBase}${path}`, {
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  })
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    throw new ApiError(res.status, body)
  }
  return res.json() as Promise<T>
}

export const api = {
  get: <T>(path: string, init?: Omit<RequestInit, 'method'>): Promise<T> =>
    request<T>(path, { ...init, method: 'GET' }),

  post: <T>(path: string, body?: unknown, init?: Omit<RequestInit, 'method' | 'body'>): Promise<T> =>
    request<T>(path, { ...init, method: 'POST', body: body !== undefined ? JSON.stringify(body) : undefined }),

  put: <T>(path: string, body?: unknown, init?: Omit<RequestInit, 'method' | 'body'>): Promise<T> =>
    request<T>(path, { ...init, method: 'PUT', body: body !== undefined ? JSON.stringify(body) : undefined }),

  delete: <T>(path: string, init?: Omit<RequestInit, 'method'>): Promise<T> =>
    request<T>(path, { ...init, method: 'DELETE' }),
}
