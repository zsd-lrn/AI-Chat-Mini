import type { Session, ModelInfo, ModelCreateInput, ModelTestInput, ModelTestResult } from '../types'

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
  createModel: (data: ModelCreateInput) =>
    request<ModelInfo>('/models', { method: 'POST', body: JSON.stringify(data) }),
  updateModel: (id: string, data: Partial<ModelCreateInput>) =>
    request<ModelInfo>(`/models/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteModel: (id: string) =>
    request<{ ok: boolean }>(`/models/${id}`, { method: 'DELETE' }),
  testModel: (data: ModelTestInput) =>
    request<ModelTestResult>('/models/test', { method: 'POST', body: JSON.stringify(data) }),
  testModelById: (id: string) =>
    request<ModelTestResult>(`/models/${id}/test`, { method: 'POST' }),
  stopGeneration: (sessionId: string) =>
    request<{ ok: boolean }>('/chat/stop', { method: 'POST', body: JSON.stringify({ session_id: sessionId }) }),
}
