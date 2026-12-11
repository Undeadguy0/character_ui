import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { getSafeErrorMessage } from '@/api/client'
import { ApiError } from '@/api/client'
import {
  acceptLoreSuggestion as acceptLoreSuggestionApi,
  generateLoreSuggestion as generateLoreSuggestionApi,
  listLoreSuggestions as listLoreSuggestionsApi,
  rejectLoreSuggestion as rejectLoreSuggestionApi,
} from '@/api/loreSuggestions'
import type { LoreSuggestion, LoreSuggestionStatus } from '@/types/loreSuggestion'

const DEFAULT_LIST_ERROR = 'Не удалось загрузить предложения по лору. Попробуйте ещё раз.'
const DEFAULT_GENERATE_ERROR = 'Не удалось сгенерировать предложение. Попробуйте ещё раз.'
const DEFAULT_ACCEPT_ERROR = 'Не удалось принять предложение. Попробуйте ещё раз.'
const DEFAULT_REJECT_ERROR = 'Не удалось отклонить предложение. Попробуйте ещё раз.'

const NO_SUGGESTIONS_MESSAGE = 'Нет предложений по обновлению лора.'
const GENERATION_FAILED_MESSAGE = 'Не удалось сгенерировать предложение. Попробуйте ещё раз.'

function isNoSuggestionsError(err: unknown): boolean {
  if (!(err instanceof ApiError)) return false
  const code = err.code.trim().toLowerCase()
  const message = err.message.trim().toLowerCase()
  return code === 'no_suggestions' || message === 'no_suggestions'
}

function isGenerationFailedError(err: unknown): boolean {
  if (!(err instanceof ApiError)) return false
  const code = err.code.trim().toLowerCase()
  const message = err.message.trim().toLowerCase()
  return code === 'generation_failed' || message === 'generation_failed'
}

function toActionError(err: unknown, fallback: string): string {
  return getSafeErrorMessage(err, fallback)
}

/**
 * Lore suggestions store.
 *
 * Character-scoped state for explicit lore/profile suggestion flows:
 * list, generate, accept, reject. Keeps profile-mutation decisions in the
 * backend; this store only reflects API state and user-safe messages.
 */
export const useLoreSuggestionsStore = defineStore('loreSuggestions', () => {
  const characterId = ref<string | null>(null)
  const suggestions = ref<LoreSuggestion[]>([])
  const isLoading = ref(false)
  const isGenerating = ref(false)
  const actingSuggestionId = ref<string | null>(null)
  const error = ref<string | null>(null)
  /** Clear, user-safe message for "no suggestions" / generation failure outcomes. */
  const generationMessage = ref<string | null>(null)

  const hasSuggestions = computed(() => suggestions.value.length > 0)
  const pendingSuggestions = computed(() =>
    suggestions.value.filter((suggestion) => suggestion.status === 'pending'),
  )
  const isActing = computed(() => actingSuggestionId.value !== null)

  function clearError(): void {
    error.value = null
  }

  function clearGenerationMessage(): void {
    generationMessage.value = null
  }

  function reset(): void {
    characterId.value = null
    suggestions.value = []
    isLoading.value = false
    isGenerating.value = false
    actingSuggestionId.value = null
    error.value = null
    generationMessage.value = null
  }

  function setCharacterScope(nextCharacterId: string | null): void {
    if (characterId.value === nextCharacterId) return
    characterId.value = nextCharacterId
    suggestions.value = []
    error.value = null
    generationMessage.value = null
    isLoading.value = false
    isGenerating.value = false
    actingSuggestionId.value = null
  }

  function upsertSuggestion(next: LoreSuggestion): void {
    const index = suggestions.value.findIndex((suggestion) => suggestion.id === next.id)
    if (index === -1) {
      suggestions.value = [next, ...suggestions.value]
      return
    }
    const nextItems = suggestions.value.slice()
    nextItems[index] = next
    suggestions.value = nextItems
  }

  /**
   * Loads lore suggestions for a character (newest-first).
   * Replaces the current list on success when the character scope still matches.
   */
  async function loadSuggestions(
    targetCharacterId: string,
    status?: LoreSuggestionStatus,
  ): Promise<LoreSuggestion[]> {
    characterId.value = targetCharacterId
    error.value = null
    isLoading.value = true
    try {
      const response = await listLoreSuggestionsApi(targetCharacterId, status)
      // Ignore stale responses when character scope changed during request.
      if (characterId.value !== targetCharacterId) return suggestions.value
      suggestions.value = response.items.slice()
      return suggestions.value
    } catch (err) {
      if (characterId.value === targetCharacterId) {
        error.value = toActionError(err, DEFAULT_LIST_ERROR)
      }
      throw err
    } finally {
      if (characterId.value === targetCharacterId) {
        isLoading.value = false
      }
    }
  }

  /**
   * Explicitly generates a lore/profile suggestion for a character.
   * On success inserts the pending suggestion. On no-op/failure (contract 400/422)
   * exposes a clear generation message and leaves profile/lore data unchanged.
   */
  async function generateSuggestion(targetCharacterId: string): Promise<LoreSuggestion | null> {
    characterId.value = targetCharacterId
    error.value = null
    generationMessage.value = null
    isGenerating.value = true
    try {
      const response = await generateLoreSuggestionApi(targetCharacterId)
      if (characterId.value !== targetCharacterId) return null
      upsertSuggestion(response.suggestion)
      return response.suggestion
    } catch (err) {
      if (characterId.value !== targetCharacterId) return null

      if (isNoSuggestionsError(err)) {
        generationMessage.value = NO_SUGGESTIONS_MESSAGE
        return null
      }
      if (isGenerationFailedError(err)) {
        generationMessage.value = GENERATION_FAILED_MESSAGE
        return null
      }

      const message = toActionError(err, DEFAULT_GENERATE_ERROR)
      error.value = message
      generationMessage.value = message
      return null
    } finally {
      if (characterId.value === targetCharacterId) {
        isGenerating.value = false
      }
    }
  }

  /**
   * Accepts a pending suggestion. Updates local suggestion state on success.
   */
  async function acceptSuggestion(
    targetCharacterId: string,
    suggestionId: string,
  ): Promise<LoreSuggestion | null> {
    characterId.value = targetCharacterId
    error.value = null
    actingSuggestionId.value = suggestionId
    try {
      const response = await acceptLoreSuggestionApi(targetCharacterId, suggestionId)
      if (characterId.value !== targetCharacterId) return null
      upsertSuggestion(response.suggestion)
      return response.suggestion
    } catch (err) {
      if (characterId.value === targetCharacterId) {
        error.value = toActionError(err, DEFAULT_ACCEPT_ERROR)
      }
      throw err
    } finally {
      if (characterId.value === targetCharacterId && actingSuggestionId.value === suggestionId) {
        actingSuggestionId.value = null
      }
    }
  }

  /**
   * Rejects a pending suggestion. Updates local suggestion state on success.
   */
  async function rejectSuggestion(
    targetCharacterId: string,
    suggestionId: string,
  ): Promise<LoreSuggestion | null> {
    characterId.value = targetCharacterId
    error.value = null
    actingSuggestionId.value = suggestionId
    try {
      const response = await rejectLoreSuggestionApi(targetCharacterId, suggestionId)
      if (characterId.value !== targetCharacterId) return null
      upsertSuggestion(response.suggestion)
      return response.suggestion
    } catch (err) {
      if (characterId.value === targetCharacterId) {
        error.value = toActionError(err, DEFAULT_REJECT_ERROR)
      }
      throw err
    } finally {
      if (characterId.value === targetCharacterId && actingSuggestionId.value === suggestionId) {
        actingSuggestionId.value = null
      }
    }
  }

  return {
    characterId,
    suggestions,
    isLoading,
    isGenerating,
    isActing,
    actingSuggestionId,
    error,
    generationMessage,
    hasSuggestions,
    pendingSuggestions,
    clearError,
    clearGenerationMessage,
    reset,
    setCharacterScope,
    loadSuggestions,
    generateSuggestion,
    acceptSuggestion,
    rejectSuggestion,
  }
})
