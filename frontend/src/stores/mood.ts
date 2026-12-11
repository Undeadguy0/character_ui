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
 * background bars for the selected character. Supports loading/refresh from
 * character-scoped /api/characters/{character_id}/mood endpoints.
 */
export const useMoodStore = defineStore('mood', () => {
  const characterId = ref<string | null>(null)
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
   * Sets the active character context for mood data.
   * Clears previously loaded character-specific state when the character changes.
   */
  function setCharacterId(id: string | null): void {
    if (characterId.value === id) return
    characterId.value = id
    mood.value = null
    journal.value = []
    pendingRequests.value = 0
    error.value = null
    isBackgroundVisible.value = false
  }

  /**
   * Loads current mood from GET /api/characters/{character_id}/mood.
   * Preserves existing journal; updates mood on success.
   * No-op when no character is selected.
   */
  async function loadMood(): Promise<MoodState | null> {
    const currentCharacterId = characterId.value
    if (!currentCharacterId) {
      mood.value = null
      return null
    }

    error.value = null
    beginRequest()
    try {
      const response = await getMood(currentCharacterId)
      if (characterId.value !== currentCharacterId) return mood.value
      mood.value = response.mood
      return mood.value
    } catch (err) {
      if (characterId.value === currentCharacterId) {
        error.value = toMoodError(err, DEFAULT_MOOD_ERROR)
      }
      throw err
    } finally {
      endRequest()
    }
  }

  /**
   * Loads mood journal from GET /api/characters/{character_id}/mood/journal.
   * API returns newest-first items; this order is preserved.
   * No-op when no character is selected.
   */
  async function loadJournal(limit?: number): Promise<EmotionLogEntry[]> {
    const currentCharacterId = characterId.value
    if (!currentCharacterId) {
      journal.value = []
      return journal.value
    }

    error.value = null
    beginRequest()
    try {
      const response = await listMoodJournal(currentCharacterId, limit)
      if (characterId.value !== currentCharacterId) return journal.value
      // Newest-first order comes from the API contract; preserve it.
      journal.value = response.items.slice()
      return journal.value
    } catch (err) {
      if (characterId.value === currentCharacterId) {
        error.value = toMoodError(err, DEFAULT_JOURNAL_ERROR)
      }
      throw err
    } finally {
      endRequest()
    }
  }

  /**
   * Refreshes both current mood and journal.
   * Uses parallel requests; keeps any successfully loaded data on partial failure.
   * No-op when no character is selected.
   */
  async function refresh(limit?: number): Promise<void> {
    const currentCharacterId = characterId.value
    if (!currentCharacterId) {
      mood.value = null
      journal.value = []
      error.value = null
      return
    }

    error.value = null
    beginRequest()
    try {
      const [moodResult, journalResult] = await Promise.allSettled([
        getMood(currentCharacterId),
        listMoodJournal(currentCharacterId, limit),
      ])

      if (characterId.value !== currentCharacterId) return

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
    if (!characterId.value) return
    try {
      await refresh(limit)
    } catch {
      // Error state is already set by refresh(); keep chat flow unaffected.
    }
  }

  function reset(): void {
    characterId.value = null
    mood.value = null
    journal.value = []
    pendingRequests.value = 0
    error.value = null
    isBackgroundVisible.value = false
  }

  return {
    characterId,
    mood,
    journal,
    isLoading,
    error,
    isBackgroundVisible,
    isEmpty,
    setCharacterId,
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
