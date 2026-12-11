import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { EmotionLogEntry, MoodState } from '@/types/mood'

/**
 * Mood store skeleton.
 *
 * Stores current mood, journal entries, and UI visibility for emotional
 * background bars. Data loading/refresh is added in the mood user story.
 */
export const useMoodStore = defineStore('mood', () => {
  const mood = ref<MoodState | null>(null)
  const journal = ref<EmotionLogEntry[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)
  const isBackgroundVisible = ref(false)

  const isEmpty = computed(
    () => !isLoading.value && mood.value === null && journal.value.length === 0,
  )

  function clearError(): void {
    error.value = null
  }

  function showBackground(): void {
    isBackgroundVisible.value = true
  }

  function hideBackground(): void {
    isBackgroundVisible.value = false
  }

  function toggleBackground(): void {
    isBackgroundVisible.value = !isBackgroundVisible.value
  }

  function reset(): void {
    mood.value = null
    journal.value = []
    isLoading.value = false
    error.value = null
    isBackgroundVisible.value = false
  }

  return {
    mood,
    journal,
    isLoading,
    error,
    isBackgroundVisible,
    isEmpty,
    clearError,
    showBackground,
    hideBackground,
    toggleBackground,
    reset,
  }
})
