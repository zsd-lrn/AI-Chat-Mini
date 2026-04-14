import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Session, Message, ModelInfo, StreamEvent, ModelCreateInput, ModelTestInput, ModelTestResult } from '../types'
import { api } from '../utils/api'
import { fetchSSE } from '../utils/stream'

export const useChatStore = defineStore('chat', () => {
  const sessions = ref<Session[]>([])
  const currentSessionId = ref<string | null>(null)
  const messages = ref<Message[]>([])
  const models = ref<ModelInfo[]>([])
  const isStreaming = ref(false)
  const streamingContent = ref('')
  const theme = ref<'light' | 'dark'>(
    (localStorage.getItem('theme') as 'light' | 'dark') || 'dark'
  )

  const currentSession = computed(() =>
    sessions.value.find(s => s.id === currentSessionId.value) || null
  )

  function toggleTheme() {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
    localStorage.setItem('theme', theme.value)
    document.documentElement.classList.toggle('dark', theme.value === 'dark')
  }

  function initTheme() {
    document.documentElement.classList.toggle('dark', theme.value === 'dark')
  }

  function stopStreaming() {
    streamingContent.value = ''
    isStreaming.value = false
  }

  function pushAssistantMessage(content: string, tokenCount = 0) {
    messages.value.push({
      id: crypto.randomUUID(),
      session_id: currentSessionId.value!,
      role: 'assistant',
      content,
      token_count: tokenCount,
      created_at: new Date().toISOString(),
    })
  }

  function handleStreamEvent(event: StreamEvent) {
    if (event.type === 'chunk' && event.content) {
      streamingContent.value += event.content
    } else if (event.type === 'done') {
      pushAssistantMessage(streamingContent.value, event.token_count || 0)
      stopStreaming()
    } else if (event.type === 'title_update' && event.title) {
      const idx = sessions.value.findIndex(s => s.id === currentSessionId.value)
      if (idx !== -1) sessions.value[idx].title = event.title
    } else if (event.type === 'error') {
      pushAssistantMessage(`⚠️ ${event.content || 'Request failed'}`)
      stopStreaming()
    } else if (event.type === 'stopped') {
      if (streamingContent.value) {
        pushAssistantMessage(streamingContent.value)
      }
      stopStreaming()
    }
  }

  async function loadModels() {
    models.value = await api.listModels()
  }

  async function loadSessions() {
    sessions.value = await api.listSessions()
  }

  async function createSession(model?: string, temperature?: number) {
    const session = await api.createSession(model, temperature)
    sessions.value.unshift(session)
    currentSessionId.value = session.id
    messages.value = []
    return session
  }

  async function selectSession(id: string) {
    currentSessionId.value = id
    const session = await api.getSession(id)
    if (session) {
      messages.value = session.messages || []
    }
  }

  async function deleteSession(id: string) {
    await api.deleteSession(id)
    sessions.value = sessions.value.filter(s => s.id !== id)
    if (currentSessionId.value === id) {
      currentSessionId.value = sessions.value[0]?.id || null
      if (currentSessionId.value) {
        await selectSession(currentSessionId.value)
      } else {
        messages.value = []
      }
    }
  }

  async function updateSession(id: string, data: Partial<Session>) {
    const updated = await api.updateSession(id, data)
    const idx = sessions.value.findIndex(s => s.id === id)
    if (idx !== -1) sessions.value[idx] = { ...sessions.value[idx], ...updated }
  }

  async function sendMessage(content: string) {
    if (isStreaming.value) return

    if (!currentSessionId.value) {
      await createSession()
    }

    const userMsg: Message = {
      id: crypto.randomUUID(),
      session_id: currentSessionId.value!,
      role: 'user',
      content,
      token_count: 0,
      created_at: new Date().toISOString(),
    }
    messages.value.push(userMsg)

    isStreaming.value = true
    streamingContent.value = ''

    const session = currentSession.value
    try {
      await fetchSSE('/api/chat/stream', {
        session_id: currentSessionId.value,
        message: content,
        model: session?.model,
        temperature: session?.temperature,
      }, handleStreamEvent)
    } catch {
      stopStreaming()
    }
  }

  async function regenerate() {
    if (!currentSessionId.value || isStreaming.value) return
    isStreaming.value = true
    streamingContent.value = ''

    const lastIdx = messages.value.findLastIndex((m: { role: string }) => m.role === 'assistant')
    if (lastIdx !== -1) messages.value.splice(lastIdx, 1)

    try {
      await fetchSSE('/api/chat/regenerate', {
        session_id: currentSessionId.value,
      }, handleStreamEvent)
    } catch {
      stopStreaming()
    }
  }

  async function stopGeneration() {
    if (!currentSessionId.value) return
    await api.stopGeneration(currentSessionId.value)
  }

  async function exportSession(format: 'markdown' | 'json' = 'markdown') {
    if (!currentSessionId.value) return
    const content = await api.exportSession(currentSessionId.value, format)
    const ext = format === 'json' ? 'json' : 'md'
    const blob = new Blob([content], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `chat-export.${ext}`
    a.click()
    URL.revokeObjectURL(url)
  }

  async function createModel(data: ModelCreateInput) {
    const model = await api.createModel(data)
    models.value.push(model)
    return model
  }

  async function updateModel(id: string, data: Partial<ModelCreateInput>) {
    const updated = await api.updateModel(id, data)
    const idx = models.value.findIndex(m => m.id === id)
    if (idx !== -1) models.value[idx] = updated
    return updated
  }

  async function deleteModel(id: string) {
    await api.deleteModel(id)
    models.value = models.value.filter(m => m.id !== id)
  }

  async function testModel(data: ModelTestInput): Promise<ModelTestResult> {
    return await api.testModel(data)
  }

  async function testModelById(id: string): Promise<ModelTestResult> {
    return await api.testModelById(id)
  }

  return {
    sessions, currentSessionId, messages, models, isStreaming, streamingContent, theme,
    currentSession,
    toggleTheme, initTheme, loadModels, loadSessions, createSession, selectSession,
    deleteSession, updateSession, sendMessage, regenerate, stopGeneration, exportSession,
    createModel, updateModel, deleteModel, testModel, testModelById,
  }
})
