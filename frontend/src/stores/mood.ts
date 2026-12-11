import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { getMood, listMoodJournal } from '@/api/mood'
import { getSafeErrorMessage } from '@/api/client'
import type { EmotionLogEntry, MoodState } from '@/types/mood'

const DEFAULT_MOOD_ERROR = 'Не удалось загрузить настроение. Попробуйте ещё раз.'
const DEFAULT_JOURNAL_ERROR = 'Не удалось загрузить дневник эмоций. Попробуйте ещё раз.'
const DEFAULT_REFRESH_ERROR = 'Не удалось обновить данные настроения. Попробуйте ещё раз.'

function toMoodError(err: unknown, fallback: string): string {
  return getSafeErrorMessage(err, fallback)
}

/**
 * Mood store.
 *
 * Stores current mood, journal entries, and UI visibility for emotional
 * background bars. Supports loading/refresh from /api/mood and /api/mood/journal.
 */
export const useMoodStore = defineStore('mood', () => {
  const mood = ref<MoodState | null>(null)
  const journal = ref<EmotionLogEntry[]>([])
  const pendingRequests = ref(0)
  const isLoading = computed(() => pendingRequests.value > 0)
  const error = ref<string | null>(null)
  const isBackgroundVisible = ref(false)

  const isEmpty = computed(
    () => !isLoading.value && mood.value === null && journal.value.length === 0,
  )

  function beginRequest(): void {
    pendingRequests.value += 1
  }

  function endRequest(): void {
    pendingRequests.value = Math.max(0, pendingRequests.value - 1)
  }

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

  /**
   * Loads current mood from GET /api/mood.
   * Preserves existing journal; updates mood on success.
   */
  async function loadMood(): Promise<MoodState | null> {
    error.value = null
    beginRequest()
    try {
      const response = await getMood()
      mood.value = response.mood
      return mood.value
    } catch (err) {
      error.value = toMoodError(err, DEFAULT_MOOD_ERROR)
      throw err
    } finally {
      endRequest()
    }
  }

  /**
   * Loads mood journal from GET /api/mood/journal.
   * API returns newest-first items; this order is preserved.
   */
  async function loadJournal(limit?: number): Promise<EmotionLogEntry[]> {
    error.value = null
    beginRequest()
    try {
      const response = await listMoodJournal(limit)
      // Newest-first order comes from the API contract; preserve it.
      journal.value = response.items.slice()
      return journal.value
    } catch (err) {
      error.value = toMoodError(err, DEFAULT_JOURNAL_ERROR)
      throw err
    } finally {
      endRequest()
    }
  }

  /**
   * Refreshes both current mood and journal.
   * Uses parallel requests; keeps any successfully loaded data on partial failure.
   */
  async function refresh(limit?: number): Promise<void> {
    error.value = null
    beginRequest()
    try {
      const [moodResult, journalResult] = await Promise.allSettled([
        getMood(),
        listMoodJournal(limit),
      ])

      if (moodResult.status === 'fulfilled') {
        mood.value = moodResult.value.mood
      }
      if (journalResult.status === 'fulfilled') {
        // Newest-first order comes from the API contract; preserve it.
        journal.value = journalResult.value.items.slice()
      }

      if (moodResult.status === 'rejected' || journalResult.status === 'rejected') {
        const firstError =
          moodResult.status === 'rejected'
            ? moodResult.reason
            : (journalResult as PromiseRejectedResult).reason
        error.value = toMoodError(firstError, DEFAULT_REFRESH_ERROR)
        throw firstError instanceof Error ? firstError : new Error(String(firstError))
      }
    } finally {
      endRequest()
    }
  }

  /**
   * Background-safe refresh for chat/evaluation events.
   * Errors are stored in state but not thrown, so chat flow is not interrupted.
   */
  async function refreshSilently(limit?: number): Promise<void> {
    try {
      await refresh(limit)
    } catch {
      // Error state is already set by refresh(); keep chat flow unaffected.
    }
  }

  function reset(): void {
    mood.value = null
    journal.value = []
    pendingRequests.value = 0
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
    loadMood,
    loadJournal,
    refresh,
    refreshSilently,
    reset,
  }
})
