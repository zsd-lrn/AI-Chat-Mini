<script setup lang="ts">
import { ref, watch, nextTick, computed } from 'vue'
import { useChatStore } from '../stores/chat'
import MessageBubble from './MessageBubble.vue'

const store = useChatStore()
const container = ref<HTMLElement>()
const userScrolled = ref(false)
const showScrollBtn = ref(false)

const streamingMessage = computed(() => {
  if (!store.isStreaming || !store.streamingContent) return null
  return {
    id: 'streaming',
    session_id: store.currentSessionId || '',
    role: 'assistant' as const,
    content: store.streamingContent,
    token_count: 0,
    created_at: new Date().toISOString(),
  }
})

function scrollToBottom() {
  if (container.value) {
    container.value.scrollTop = container.value.scrollHeight
    userScrolled.value = false
    showScrollBtn.value = false
  }
}

function onScroll() {
  if (!container.value) return
  const { scrollTop, scrollHeight, clientHeight } = container.value
  const atBottom = scrollHeight - scrollTop - clientHeight < 50
  userScrolled.value = !atBottom
  showScrollBtn.value = !atBottom
}

watch(
  () => [store.messages.length, store.streamingContent],
  () => {
    if (!userScrolled.value) nextTick(scrollToBottom)
  },
)

const suggestions = ['What is a closure in JavaScript?', 'Explain async/await in Python', 'How does Docker work?', 'Write a Vue3 component example']

async function handleSuggestion(text: string) {
  if (!store.currentSessionId) {
    await store.createSession()
  }
  store.sendMessage(text)
}
</script>

<template>
  <div class="flex-1 flex flex-col overflow-hidden relative">
    <div class="flex items-center justify-between px-4 py-3 border-b" style="border-color: var(--color-border);">
      <span class="font-medium text-sm" style="color: var(--color-text);">
        {{ store.currentSession?.title || 'AI Chat Mini' }}
      </span>
      <div class="flex items-center gap-2">
        <span v-if="store.currentSession" class="text-xs px-2 py-1 rounded" style="background-color: var(--color-bg-secondary); color: var(--color-text-secondary);">
          {{ store.currentSession.model }}
        </span>
      </div>
    </div>

    <div
      v-if="store.messages.length || store.isStreaming"
      ref="container"
      @scroll="onScroll"
      class="flex-1 overflow-y-auto py-4"
    >
      <MessageBubble
        v-for="msg in store.messages"
        :key="msg.id"
        :message="msg"
        @regenerate="store.regenerate()"
      />
      <MessageBubble
        v-if="streamingMessage"
        :message="streamingMessage"
        :is-streaming="true"
      />
    </div>

    <div v-else class="flex-1 flex flex-col items-center justify-center px-4">
      <div class="w-16 h-16 rounded-2xl gradient-brand flex items-center justify-center text-white text-2xl font-bold mb-4">AI</div>
      <h2 class="text-xl font-semibold mb-2" style="color: var(--color-text);">Welcome to AI Chat Mini</h2>
      <p class="text-sm mb-6" style="color: var(--color-text-secondary);">Start a conversation or pick a suggestion below</p>
      <div class="grid grid-cols-2 gap-2 max-w-md">
        <button
          v-for="s in suggestions"
          :key="s"
          @click="handleSuggestion(s)"
          class="text-left text-xs px-3 py-2.5 rounded-lg border transition-all duration-200 hover:scale-[1.02] cursor-pointer"
          style="border-color: var(--color-border); color: var(--color-text-secondary); background-color: var(--color-bg-secondary);"
        >
          {{ s }}
        </button>
      </div>
    </div>

    <Transition name="fade">
      <button
        v-if="showScrollBtn"
        @click="scrollToBottom"
        class="absolute bottom-20 right-4 w-10 h-10 rounded-full shadow-lg flex items-center justify-center transition-all duration-200 hover:scale-110 cursor-pointer"
        style="background-color: var(--color-bg-secondary); color: var(--color-text);"
      >
        ↓
      </button>
    </Transition>
  </div>
</template>

<style scoped>
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
