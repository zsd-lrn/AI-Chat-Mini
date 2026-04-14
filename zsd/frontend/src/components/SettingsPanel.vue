<script setup lang="ts">
import { ref, watch } from 'vue'
import { useChatStore } from '../stores/chat'

const store = useChatStore()
const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const selectedModel = ref(store.currentSession?.model || '')
const temperature = ref(store.currentSession?.temperature || 0.7)

watch(() => store.currentSession, (s) => {
  if (s) {
    selectedModel.value = s.model
    temperature.value = s.temperature
  }
})

async function handleSave() {
  if (store.currentSessionId) {
    await store.updateSession(store.currentSessionId, {
      model: selectedModel.value,
      temperature: temperature.value,
    })
  }
  emit('close')
}

function handleExport(format: 'markdown' | 'json') {
  store.exportSession(format)
}
</script>

<template>
  <Transition name="slide">
    <div v-if="visible" class="fixed inset-0 z-50 flex justify-end" @click.self="emit('close')">
      <div
        class="w-80 h-full shadow-2xl p-6 flex flex-col border-l overflow-y-auto"
        style="background-color: var(--color-bg); border-color: var(--color-border);"
      >
        <div class="flex items-center justify-between mb-6">
          <h3 class="font-semibold" style="color: var(--color-text);">Settings</h3>
          <button @click="emit('close')" class="text-lg cursor-pointer" style="color: var(--color-text-secondary);">✕</button>
        </div>

        <label class="text-xs font-medium mb-2" style="color: var(--color-text-secondary);">Model</label>
        <select
          v-model="selectedModel"
          class="w-full rounded-lg px-3 py-2.5 text-sm mb-5 border outline-none"
          style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);"
        >
          <option v-for="m in store.models" :key="m.id" :value="m.model_id">{{ m.name }}</option>
        </select>

        <label class="text-xs font-medium mb-2" style="color: var(--color-text-secondary);">
          Temperature: {{ temperature.toFixed(1) }}
        </label>
        <input
          v-model.number="temperature"
          type="range" min="0" max="2" step="0.1"
          class="w-full mb-5 accent-[var(--color-primary)]"
        />

        <button
          @click="handleSave"
          class="w-full py-2.5 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-[0.98] transition-all duration-200 mb-6 cursor-pointer"
        >
          Save
        </button>

        <label class="text-xs font-medium mb-2" style="color: var(--color-text-secondary);">Export Chat</label>
        <div class="flex gap-2">
          <button
            @click="handleExport('markdown')"
            class="flex-1 py-2 rounded-lg text-sm border transition-all duration-200 hover:scale-[1.02] cursor-pointer"
            style="border-color: var(--color-border); color: var(--color-text);"
          >
            Markdown
          </button>
          <button
            @click="handleExport('json')"
            class="flex-1 py-2 rounded-lg text-sm border transition-all duration-200 hover:scale-[1.02] cursor-pointer"
            style="border-color: var(--color-border); color: var(--color-text);"
          >
            JSON
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.slide-enter-active, .slide-leave-active { transition: all 0.3s ease; }
.slide-enter-from, .slide-leave-to { opacity: 0; }
.slide-enter-from > div, .slide-leave-to > div { transform: translateX(100%); }
</style>
