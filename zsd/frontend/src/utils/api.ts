import type { Session, ModelInfo } from '../types'

const BASE = '/api'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export const api = {
  listSessions: () => request<Session[]>('/sessions'),
  createSession: (model?: string, temperature?: number) =>
    request<Session>('/sessions', { method: 'POST', body: JSON.stringify({ model, temperature }) }),
  getSession: (id: string) => request<Session>(`/sessions/${id}`),
  updateSession: (id: string, data: Partial<Session>) =>
    request<Session>(`/sessions/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteSession: (id: string) =>
    request<{ ok: boolean }>(`/sessions/${id}`, { method: 'DELETE' }),
  exportSession: (id: string, format: 'markdown' | 'json' = 'markdown') =>
    fetch(`${BASE}/sessions/${id}/export?format=${format}`).then(r => r.text()),
  listModels: () => request<ModelInfo[]>('/models'),
  stopGeneration: (sessionId: string) =>
    request<{ ok: boolean }>('/chat/stop', { method: 'POST', body: JSON.stringify({ session_id: sessionId }) }),
}
