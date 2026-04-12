<script setup lang="ts">
import { useChatStore } from '../stores/chat'

const store = useChatStore()
</script>

<template>
  <button
    @click="store.toggleTheme()"
    class="w-10 h-10 rounded-lg flex items-center justify-center transition-all duration-200 hover:scale-110 cursor-pointer"
    style="background-color: var(--color-bg-secondary);"
    :title="store.theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'"
  >
    <span class="text-base">{{ store.theme === 'dark' ? '☀️' : '🌙' }}</span>
  </button>
</template>
