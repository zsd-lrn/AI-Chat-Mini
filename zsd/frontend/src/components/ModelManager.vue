<script setup lang="ts">
import { ref } from 'vue'
import { useChatStore } from '../stores/chat'
import ModelFormModal from './ModelFormModal.vue'
import type { ModelInfo } from '../types'

const store = useChatStore()
const emit = defineEmits<{ (e: 'back'): void }>()

const showForm = ref(false)
const editingModel = ref<ModelInfo | null>(null)
const testingId = ref<string | null>(null)
const testResults = ref<Record<string, { success: boolean; error?: string }>>({})
const deleteConfirmId = ref<string | null>(null)

function handleAdd() {
  editingModel.value = null
  showForm.value = true
}

function handleEdit(model: ModelInfo) {
  editingModel.value = model
  showForm.value = true
}

async function handleSubmit(data: { name: string; model_id: string; base_url: string; api_key?: string }) {
  if (editingModel.value) {
    await store.updateModel(editingModel.value.id, data)
  } else {
    await store.createModel(data as { name: string; model_id: string; base_url: string; api_key: string })
  }
  showForm.value = false
}

async function handleDelete(id: string) {
  await store.deleteModel(id)
  deleteConfirmId.value = null
}

async function handleTest(model: ModelInfo) {
  testingId.value = model.id
  testResults.value[model.id] = { success: false }
  const result = await store.testModel({
    model_id: model.model_id,
    base_url: model.base_url,
    api_key: '',
  })
  testResults.value[model.id] = result
  testingId.value = null
}
</script>

<template>
  <div class="flex-1 flex flex-col min-h-0 overflow-y-auto">
    <div class="max-w-3xl w-full mx-auto px-6 py-8">
      <div class="flex items-center justify-between mb-6">
        <div class="flex items-center gap-3">
          <button @click="emit('back')"
            class="text-sm px-2 py-1 rounded-lg transition-colors duration-200 cursor-pointer"
            style="color: var(--color-text-secondary);">
            ← Back
          </button>
          <h2 class="text-xl font-semibold" style="color: var(--color-text);">Model Management</h2>
        </div>
        <button @click="handleAdd"
          class="px-4 py-2 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-[0.98] transition-all duration-200 cursor-pointer">
          + Add Model
        </button>
      </div>

      <div v-if="store.models.length === 0" class="text-center py-16">
        <div class="text-4xl mb-4">🤖</div>
        <p class="text-sm mb-4" style="color: var(--color-text-secondary);">No models configured yet</p>
        <button @click="handleAdd"
          class="px-4 py-2 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 cursor-pointer">
          Add Your First Model
        </button>
      </div>

      <div v-else class="space-y-3">
        <div v-for="model in store.models" :key="model.id"
          class="rounded-xl border p-4 transition-all duration-200"
          style="border-color: var(--color-border); background-color: var(--color-bg-secondary);">

          <div class="flex items-start justify-between mb-3">
            <div>
              <h3 class="font-medium text-base" style="color: var(--color-text);">{{ model.name }}</h3>
              <p class="text-xs mt-0.5" style="color: var(--color-text-secondary);">{{ model.model_id }}</p>
            </div>
            <div class="flex gap-2">
              <button @click="handleTest(model)"
                :disabled="testingId === model.id"
                class="text-xs px-3 py-1.5 rounded-lg border transition-all duration-200 cursor-pointer disabled:opacity-50"
                style="border-color: var(--color-border); color: var(--color-text-secondary);">
                {{ testingId === model.id ? 'Testing...' : 'Test' }}
              </button>
              <button @click="handleEdit(model)"
                class="text-xs px-3 py-1.5 rounded-lg border transition-all duration-200 cursor-pointer"
                style="border-color: var(--color-border); color: var(--color-text-secondary);">
                Edit
              </button>
              <button v-if="deleteConfirmId !== model.id"
                @click="deleteConfirmId = model.id"
                class="text-xs px-3 py-1.5 rounded-lg border transition-all duration-200 cursor-pointer"
                style="border-color: var(--color-border); color: var(--color-text-secondary);">
                Delete
              </button>
              <button v-else
                @click="handleDelete(model.id)"
                class="text-xs px-3 py-1.5 rounded-lg border border-red-400 text-red-400 transition-all duration-200 cursor-pointer">
                Confirm?
              </button>
            </div>
          </div>

          <div class="flex flex-wrap gap-x-6 gap-y-1 text-xs" style="color: var(--color-text-secondary);">
            <span>URL: {{ model.base_url }}</span>
            <span>Key: {{ model.api_key_masked }}</span>
          </div>

          <div v-if="testResults[model.id]" class="mt-2 text-xs">
            <span v-if="testResults[model.id].success" class="text-green-400">✓ Connection successful</span>
            <span v-else class="text-red-400">✗ {{ testResults[model.id].error || 'Connection failed' }}</span>
          </div>
        </div>
      </div>
    </div>

    <ModelFormModal
      :visible="showForm"
      :edit-model="editingModel"
      @close="showForm = false"
      @submit="handleSubmit"
    />
  </div>
</template>
