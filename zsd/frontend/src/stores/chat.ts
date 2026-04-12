import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Session, Message, ModelInfo, StreamEvent } from '../types'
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

  async function loadModels() {
    models.value = await api.listModels()
  }

  async function loadSessions() {
    sessions.value = await api.listSessions()
  }

  async function createSession(model?: string, temperature?: number) {
    const session = await api.createSession(model, temperature)
    sessions.value.unshift(session)
    await selectSession(session.id)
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
    if (!currentSessionId.value || isStreaming.value) return

    const userMsg: Message = {
      id: crypto.randomUUID(),
      session_id: currentSessionId.value,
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
      }, (event: StreamEvent) => {
        if (event.type === 'chunk' && event.content) {
          streamingContent.value += event.content
        } else if (event.type === 'done') {
          const assistantMsg: Message = {
            id: crypto.randomUUID(),
            session_id: currentSessionId.value!,
            role: 'assistant',
            content: streamingContent.value,
            token_count: event.token_count || 0,
            created_at: new Date().toISOString(),
          }
          messages.value.push(assistantMsg)
          streamingContent.value = ''
          isStreaming.value = false
        } else if (event.type === 'title_update' && event.title) {
          const idx = sessions.value.findIndex(s => s.id === currentSessionId.value)
          if (idx !== -1) sessions.value[idx].title = event.title
        } else if (event.type === 'error') {
          streamingContent.value = ''
          isStreaming.value = false
        } else if (event.type === 'stopped') {
          if (streamingContent.value) {
            const assistantMsg: Message = {
              id: crypto.randomUUID(),
              session_id: currentSessionId.value!,
              role: 'assistant',
              content: streamingContent.value,
              token_count: 0,
              created_at: new Date().toISOString(),
            }
            messages.value.push(assistantMsg)
          }
          streamingContent.value = ''
          isStreaming.value = false
        }
      })
    } catch {
      isStreaming.value = false
      streamingContent.value = ''
    }
  }

  async function regenerate() {
    if (!currentSessionId.value || isStreaming.value) return
    isStreaming.value = true
    streamingContent.value = ''

    const lastIdx = messages.value.findLastIndex(m => m.role === 'assistant')
    if (lastIdx !== -1) messages.value.splice(lastIdx, 1)

    try {
      await fetchSSE('/api/chat/regenerate', {
        session_id: currentSessionId.value,
      }, (event: StreamEvent) => {
        if (event.type === 'chunk' && event.content) {
          streamingContent.value += event.content
        } else if (event.type === 'done') {
          const assistantMsg: Message = {
            id: crypto.randomUUID(),
            session_id: currentSessionId.value!,
            role: 'assistant',
            content: streamingContent.value,
            token_count: event.token_count || 0,
            created_at: new Date().toISOString(),
          }
          messages.value.push(assistantMsg)
          streamingContent.value = ''
          isStreaming.value = false
        }
      })
    } catch {
      isStreaming.value = false
      streamingContent.value = ''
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

  return {
    sessions, currentSessionId, messages, models, isStreaming, streamingContent, theme,
    currentSession,
    toggleTheme, initTheme, loadModels, loadSessions, createSession, selectSession,
    deleteSession, updateSession, sendMessage, regenerate, stopGeneration, exportSession,
  }
})
