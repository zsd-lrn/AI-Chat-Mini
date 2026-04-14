<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useChatStore } from './stores/chat'
import Sidebar from './components/Sidebar.vue'
import ChatWindow from './components/ChatWindow.vue'
import InputBar from './components/InputBar.vue'
import SettingsPanel from './components/SettingsPanel.vue'
import ThemeToggle from './components/ThemeToggle.vue'
import ModelManager from './components/ModelManager.vue'

const store = useChatStore()
const sidebarOpen = ref(false)
const settingsOpen = ref(false)
const currentView = ref<'chat' | 'models'>('chat')

onMounted(async () => {
  store.initTheme()
  await Promise.all([store.loadModels(), store.loadSessions()])
  if (store.sessions.length) {
    await store.selectSession(store.sessions[0].id)
  }
})
</script>

<template>
  <div class="h-screen flex overflow-hidden" style="background-color: var(--color-bg);">
    <div class="hidden md:flex w-[220px] flex-shrink-0 border-r" style="border-color: var(--color-border);">
      <Sidebar class="w-full" @model-manage="currentView = 'models'" />
    </div>

    <Transition name="slide-left">
      <div v-if="sidebarOpen" class="fixed inset-0 z-40 md:hidden flex">
        <div class="w-[260px] shadow-2xl">
          <Sidebar @close="sidebarOpen = false" @model-manage="currentView = 'models'" />
        </div>
        <div class="flex-1 bg-black/30" @click="sidebarOpen = false" />
      </div>
    </Transition>

    <div class="flex-1 flex flex-col min-w-0">
      <div class="flex md:hidden items-center gap-3 px-4 py-2 border-b" style="border-color: var(--color-border);">
        <button @click="sidebarOpen = true" class="text-lg cursor-pointer" style="color: var(--color-text);">☰</button>
        <span class="text-sm font-medium flex-1 truncate" style="color: var(--color-text);">
          {{ store.currentSession?.title || 'AI Chat Mini' }}
        </span>
        <button @click="settingsOpen = true" class="text-sm cursor-pointer" style="color: var(--color-text-secondary);">⚙️</button>
        <ThemeToggle />
      </div>

      <div class="hidden md:flex items-center justify-end gap-2 px-4 py-2">
        <button @click="settingsOpen = true" class="text-sm px-3 py-1.5 rounded-lg transition-colors duration-200 cursor-pointer"
          style="color: var(--color-text-secondary);" title="Settings">
          ⚙️ Settings
        </button>
        <ThemeToggle />
      </div>

      <template v-if="currentView === 'chat'">
        <ChatWindow />
        <InputBar />
      </template>
      <ModelManager v-else @back="currentView = 'chat'" />
    </div>

    <SettingsPanel :visible="settingsOpen" @close="settingsOpen = false" />
  </div>
</template>

<style scoped>
.slide-left-enter-active, .slide-left-leave-active { transition: all 0.3s ease; }
.slide-left-enter-from, .slide-left-leave-to { opacity: 0; }
.slide-left-enter-from > div:first-child, .slide-left-leave-to > div:first-child { transform: translateX(-100%); }
</style>
