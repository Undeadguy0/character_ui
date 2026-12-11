import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { MemoryFact } from '@/types/memory'

/**
 * Memory facts store skeleton.
 *
 * Holds memory tab state (facts list + loading/error). CRUD actions are wired
 * in the memory user story.
 */
export const useMemoryStore = defineStore('memory', () => {
  const facts = ref<MemoryFact[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  const isEmpty = computed(() => !isLoading.value && facts.value.length === 0)

  function clearError(): void {
    error.value = null
  }

  function reset(): void {
    facts.value = []
    isLoading.value = false
    error.value = null
  }

  return {
    facts,
    isLoading,
    error,
    isEmpty,
    clearError,
    reset,
  }
})
