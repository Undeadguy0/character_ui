import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { StyleChangeEvent, StyleProfile } from '@/types/style'

/**
 * Style store skeleton.
 *
 * Stores the current style profile and change history. Load/feedback/reset
 * actions are wired in later user stories.
 */
export const useStyleStore = defineStore('style', () => {
  const profile = ref<StyleProfile | null>(null)
  const history = ref<StyleChangeEvent[]>([])
  const historyTotal = ref(0)
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  const isEmpty = computed(
    () => !isLoading.value && profile.value === null && history.value.length === 0,
  )

  function clearError(): void {
    error.value = null
  }

  function reset(): void {
    profile.value = null
    history.value = []
    historyTotal.value = 0
    isLoading.value = false
    error.value = null
  }

  return {
    profile,
    history,
    historyTotal,
    isLoading,
    error,
    isEmpty,
    clearError,
    reset,
  }
})
