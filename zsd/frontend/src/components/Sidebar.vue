<script setup lang="ts">
import { computed } from 'vue'
import { useChatStore } from '../stores/chat'

const store = useChatStore()

const emit = defineEmits<{ (e: 'close'): void; (e: 'modelManage'): void }>()

const groupedSessions = computed(() => {
  const today = new Date()
  const yesterday = new Date(today)
  yesterday.setDate(yesterday.getDate() - 1)

  const groups: { label: string; items: typeof store.sessions }[] = [
    { label: 'Today', items: [] },
    { label: 'Yesterday', items: [] },
    { label: 'Earlier', items: [] },
  ]

  for (const s of store.sessions) {
    const d = new Date(s.updated_at)
    if (d.toDateString() === today.toDateString()) groups[0].items.push(s)
    else if (d.toDateString() === yesterday.toDateString()) groups[1].items.push(s)
    else groups[2].items.push(s)
  }
  return groups.filter(g => g.items.length > 0)
})

async function handleNew() {
  await store.createSession()
  emit('close')
}

async function handleSelect(id: string) {
  await store.selectSession(id)
  emit('close')
}

async function handleDelete(e: Event, id: string) {
  e.stopPropagation()
  await store.deleteSession(id)
}
</script>

<template>
  <div class="flex flex-col h-full" style="background-color: var(--color-bg-sidebar);">
    <div class="flex items-center gap-2 p-4 pb-2">
      <div class="w-8 h-8 rounded-lg gradient-brand flex items-center justify-center text-white text-sm font-bold">AI</div>
      <span class="font-semibold text-base" style="color: var(--color-text);">AI Chat Mini</span>
    </div>

    <div class="px-3 py-2">
      <button
        @click="handleNew"
        class="w-full py-2.5 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-[0.98] transition-all duration-200 cursor-pointer"
      >
        + New Chat
      </button>
    </div>

    <div class="flex-1 overflow-y-auto px-3 py-1">
      <template v-for="group in groupedSessions" :key="group.label">
        <div class="text-xs font-medium mt-3 mb-1 px-2" style="color: var(--color-text-secondary);">
          {{ group.label }}
        </div>
        <div
          v-for="s in group.items"
          :key="s.id"
          @click="handleSelect(s.id)"
          class="group flex items-center gap-2 px-3 py-2.5 rounded-lg cursor-pointer transition-all duration-200 mb-0.5"
          :style="{
            backgroundColor: s.id === store.currentSessionId ? 'var(--color-bg-secondary)' : 'transparent',
          }"
        >
          <span class="flex-1 text-sm truncate" style="color: var(--color-text);">{{ s.title }}</span>
          <button
            @click="(e) => handleDelete(e, s.id)"
            class="opacity-0 group-hover:opacity-100 text-xs transition-opacity duration-200 hover:text-red-400"
            style="color: var(--color-text-secondary);"
          >
            ✕
          </button>
        </div>
      </template>
    </div>

    <div class="px-3 py-3 border-t" style="border-color: var(--color-border);">
      <button
        @click="emit('modelManage'); emit('close')"
        class="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg text-sm transition-all duration-200 cursor-pointer"
        style="color: var(--color-text-secondary);"
        onmouseover="this.style.backgroundColor='var(--color-bg-secondary)'"
        onmouseout="this.style.backgroundColor='transparent'"
      >
        ⚙ Model Management
      </button>
    </div>
  </div>
</template>
