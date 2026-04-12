<script setup lang="ts">
import { ref } from 'vue'
import { useChatStore } from '../stores/chat'

const store = useChatStore()
const input = ref('')
const textarea = ref<HTMLTextAreaElement>()

function autoResize() {
  if (!textarea.value) return
  textarea.value.style.height = 'auto'
  textarea.value.style.height = Math.min(textarea.value.scrollHeight, 150) + 'px'
}

async function handleSend() {
  const text = input.value.trim()
  if (!text || store.isStreaming) return

  if (!store.currentSessionId) {
    await store.createSession()
  }

  input.value = ''
  if (textarea.value) textarea.value.style.height = 'auto'
  store.sendMessage(text)
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}
</script>

<template>
  <div class="px-4 py-3 border-t" style="border-color: var(--color-border);">
    <div class="flex items-end gap-2 max-w-4xl mx-auto">
      <textarea
        ref="textarea"
        v-model="input"
        @input="autoResize"
        @keydown="handleKeydown"
        :placeholder="store.isStreaming ? 'AI is thinking...' : 'Type a message... (Shift+Enter for new line)'"
        :disabled="store.isStreaming"
        rows="1"
        class="flex-1 resize-none rounded-xl px-4 py-3 text-sm border outline-none transition-all duration-200 focus:ring-2 focus:ring-[var(--color-primary)]/30"
        style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);"
      />
      <button
        v-if="!store.isStreaming"
        @click="handleSend"
        :disabled="!input.trim()"
        class="px-5 py-3 rounded-xl text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-95 transition-all duration-200 disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
      >
        Send
      </button>
      <button
        v-else
        @click="store.stopGeneration()"
        class="px-5 py-3 rounded-xl text-white text-sm font-medium bg-red-500 hover:bg-red-600 active:scale-95 transition-all duration-200 cursor-pointer"
      >
        Stop
      </button>
    </div>
  </div>
</template>
