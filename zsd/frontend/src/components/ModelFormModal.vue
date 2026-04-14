<script setup lang="ts">
import { ref, watch } from 'vue'
import type { ModelInfo } from '../types'

const props = defineProps<{
  visible: boolean
  editModel: ModelInfo | null
}>()
const emit = defineEmits<{
  (e: 'close'): void
  (e: 'submit', data: { name: string; model_id: string; base_url: string; api_key: string }): void
}>()

const name = ref('')
const modelId = ref('')
const baseUrl = ref('')
const apiKey = ref('')
const showKey = ref(false)

watch(() => props.visible, (v) => {
  if (v && props.editModel) {
    name.value = props.editModel.name
    modelId.value = props.editModel.model_id
    baseUrl.value = props.editModel.base_url
    apiKey.value = ''
  } else if (v) {
    name.value = ''
    modelId.value = ''
    baseUrl.value = ''
    apiKey.value = ''
  }
  showKey.value = false
})

function handleSubmit() {
  if (!name.value || !modelId.value || !baseUrl.value || (!apiKey.value && !props.editModel)) return
  const data: any = { name: name.value, model_id: modelId.value, base_url: baseUrl.value }
  if (apiKey.value) data.api_key = apiKey.value
  emit('submit', data)
}
</script>

<template>
  <Transition name="fade">
    <div v-if="visible" class="fixed inset-0 z-50 flex items-center justify-center" @click.self="emit('close')">
      <div class="absolute inset-0 bg-black/40" />
      <div
        class="relative w-[420px] max-w-[90vw] rounded-xl shadow-2xl p-6 border"
        style="background-color: var(--color-bg); border-color: var(--color-border);"
      >
        <h3 class="text-lg font-semibold mb-5" style="color: var(--color-text);">
          {{ editModel ? 'Edit Model' : 'Add Model' }}
        </h3>

        <div class="space-y-4">
          <div>
            <label class="text-xs font-medium mb-1 block" style="color: var(--color-text-secondary);">Display Name</label>
            <input v-model="name" placeholder="e.g. DeepSeek Chat"
              class="w-full rounded-lg px-3 py-2.5 text-sm border outline-none"
              style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);" />
          </div>

          <div>
            <label class="text-xs font-medium mb-1 block" style="color: var(--color-text-secondary);">Model ID</label>
            <input v-model="modelId" placeholder="e.g. deepseek-chat"
              class="w-full rounded-lg px-3 py-2.5 text-sm border outline-none"
              style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);" />
          </div>

          <div>
            <label class="text-xs font-medium mb-1 block" style="color: var(--color-text-secondary);">Base URL</label>
            <input v-model="baseUrl" placeholder="e.g. https://api.deepseek.com/v1"
              class="w-full rounded-lg px-3 py-2.5 text-sm border outline-none"
              style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);" />
          </div>

          <div>
            <label class="text-xs font-medium mb-1 block" style="color: var(--color-text-secondary);">
              API Key {{ editModel ? '(leave empty to keep current)' : '' }}
            </label>
            <div class="relative">
              <input v-model="apiKey" :type="showKey ? 'text' : 'password'" placeholder="sk-..."
                class="w-full rounded-lg px-3 py-2.5 pr-10 text-sm border outline-none"
                style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);" />
              <button @click="showKey = !showKey" type="button"
                class="absolute right-2 top-1/2 -translate-y-1/2 text-sm cursor-pointer"
                style="color: var(--color-text-secondary);">
                {{ showKey ? '🙈' : '👁' }}
              </button>
            </div>
          </div>
        </div>

        <div class="flex gap-3 mt-6">
          <button @click="emit('close')"
            class="flex-1 py-2.5 rounded-lg text-sm border transition-all duration-200 cursor-pointer"
            style="border-color: var(--color-border); color: var(--color-text);">
            Cancel
          </button>
          <button @click="handleSubmit"
            class="flex-1 py-2.5 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-[0.98] transition-all duration-200 cursor-pointer">
            {{ editModel ? 'Save' : 'Add' }}
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
