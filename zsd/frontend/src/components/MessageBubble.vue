<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Message } from '../types'
import { renderMarkdown } from '../utils/markdown'

const props = defineProps<{
  message: Message
  isStreaming?: boolean
}>()

const emit = defineEmits<{ (e: 'regenerate'): void }>()

const isUser = computed(() => props.message.role === 'user')
const rendered = computed(() => isUser.value ? props.message.content : renderMarkdown(props.message.content))
const copied = ref(false)

function copyContent() {
  navigator.clipboard.writeText(props.message.content)
  copied.value = true
  setTimeout(() => (copied.value = false), 2000)
}
</script>

<template>
  <div class="message-enter flex gap-3 px-4 py-2" :class="isUser ? 'flex-row-reverse' : 'flex-row'">
    <div
      class="w-8 h-8 rounded-full flex-shrink-0 flex items-center justify-center text-white text-xs font-bold"
      :class="isUser ? 'gradient-brand' : ''"
      :style="!isUser ? 'background: var(--color-bg-secondary); color: var(--color-primary);' : ''"
    >
      {{ isUser ? 'U' : 'AI' }}
    </div>

    <div :class="isUser ? 'max-w-[70%]' : 'max-w-[75%]'">
      <div
        class="px-4 py-3 text-sm leading-relaxed"
        :class="isUser
          ? 'rounded-2xl rounded-br-sm gradient-brand text-white'
          : 'rounded-2xl rounded-bl-sm'"
        :style="!isUser ? `background-color: var(--color-bubble-ai); color: var(--color-bubble-ai-text);` : ''"
      >
        <div v-if="isUser">{{ message.content }}</div>
        <div v-else v-html="rendered" class="prose prose-sm max-w-none" :class="isStreaming ? 'typing-cursor' : ''" />
      </div>

      <div v-if="!isUser && !isStreaming" class="flex items-center gap-3 mt-1.5 pl-1 opacity-0 hover:opacity-100 transition-opacity duration-200"
           style="color: var(--color-text-secondary);">
        <button @click="copyContent" class="text-xs hover:text-[var(--color-primary)] transition-colors cursor-pointer">
          {{ copied ? '✓ Copied' : '📋 Copy' }}
        </button>
        <button @click="emit('regenerate')" class="text-xs hover:text-[var(--color-primary)] transition-colors cursor-pointer">
          🔄 Regenerate
        </button>
        <span v-if="message.token_count" class="text-xs ml-auto">{{ message.token_count }} tokens</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.prose :deep(pre) {
  border-radius: 8px;
  margin: 8px 0;
  padding: 12px;
  overflow-x: auto;
  font-size: 13px;
}
.prose :deep(code:not(pre code)) {
  background: var(--color-bg);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}
.prose :deep(p) { margin: 4px 0; }
.prose :deep(ul), .prose :deep(ol) { padding-left: 20px; margin: 4px 0; }
</style>
