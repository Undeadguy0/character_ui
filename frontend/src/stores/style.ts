import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { getSafeErrorMessage } from '@/api/client'
import {
  getStyleProfile,
  listStyleHistory,
  resetStyle as resetStyleApi,
} from '@/api/style'
import type {
  StyleChangeEvent,
  StyleFeedbackResponse,
  StyleProfile,
  StyleProfileResponse,
  StyleResetResponse,
} from '@/types/style'

const DEFAULT_PROFILE_ERROR = 'Не удалось загрузить настройки стиля. Попробуйте ещё раз.'
const DEFAULT_HISTORY_ERROR = 'Не удалось загрузить историю изменений стиля. Попробуйте ещё раз.'
const DEFAULT_REFRESH_ERROR = 'Не удалось обновить данные стиля. Попробуйте ещё раз.'
const DEFAULT_RESET_ERROR = 'Не удалось сбросить стиль. Попробуйте ещё раз.'

function toStyleError(err: unknown, fallback: string): string {
  return getSafeErrorMessage(err, fallback)
}

/**
 * Style store.
 *
 * Stores the current style profile and auditable change history.
 * Supports loading profile/history, applying feedback results, and resetting
 * the style to defaults with explicit loading/empty/error states.
 */
export const useStyleStore = defineStore('style', () => {
  const profile = ref<StyleProfile | null>(null)
  const history = ref<StyleChangeEvent[]>([])
  const historyTotal = ref(0)
  const pendingRequests = ref(0)
  const isLoading = computed(() => pendingRequests.value > 0)
  const error = ref<string | null>(null)

  const isEmpty = computed(
    () => !isLoading.value && profile.value === null && history.value.length === 0,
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

  function applyProfile(nextProfile: StyleProfile | StyleProfileResponse): void {
    profile.value = nextProfile
  }

  /**
   * Loads current style profile from GET /api/style.
   * Preserves existing history; updates profile on success.
   */
  async function loadProfile(): Promise<StyleProfileResponse> {
    error.value = null
    beginRequest()
    try {
      const response = await getStyleProfile()
      applyProfile(response)
      return response
    } catch (err) {
      error.value = toStyleError(err, DEFAULT_PROFILE_ERROR)
      throw err
    } finally {
      endRequest()
    }
  }

  /**
   * Loads style change history from GET /api/style/history.
   * API returns newest-first items; this order is preserved.
   */
  async function loadHistory(
    options: { limit?: number; offset?: number } = {},
  ): Promise<StyleChangeEvent[]> {
    error.value = null
    beginRequest()
    try {
      const response = await listStyleHistory(options)
      // Newest-first order comes from the API contract; preserve it.
      history.value = response.items.slice()
      historyTotal.value = response.total
      return history.value
    } catch (err) {
      error.value = toStyleError(err, DEFAULT_HISTORY_ERROR)
      throw err
    } finally {
      endRequest()
    }
  }

  /**
   * Refreshes both profile and history.
   * Uses parallel requests; keeps any successfully loaded data on partial failure.
   */
  async function refresh(
    options: { limit?: number; offset?: number } = {},
  ): Promise<void> {
    error.value = null
    beginRequest()
    try {
      const [profileResult, historyResult] = await Promise.allSettled([
        getStyleProfile(),
        listStyleHistory(options),
      ])

      if (profileResult.status === 'fulfilled') {
        applyProfile(profileResult.value)
      }
      if (historyResult.status === 'fulfilled') {
        // Newest-first order comes from the API contract; preserve it.
        history.value = historyResult.value.items.slice()
        historyTotal.value = historyResult.value.total
      }

      if (profileResult.status === 'rejected' || historyResult.status === 'rejected') {
        const firstError =
          profileResult.status === 'rejected'
            ? profileResult.reason
            : (historyResult as PromiseRejectedResult).reason
        error.value = toStyleError(firstError, DEFAULT_REFRESH_ERROR)
        throw firstError instanceof Error ? firstError : new Error(String(firstError))
      }
    } finally {
      endRequest()
    }
  }

  /**
   * Applies a feedback mutation result returned by the style API.
   * Updates the profile immediately and refreshes history so the new
   * change event ("what/why") becomes visible.
   */
  async function applyFeedbackResult(
    response: StyleFeedbackResponse,
    historyOptions: { limit?: number; offset?: number } = {},
  ): Promise<void> {
    applyProfile(response.profile)
    error.value = null
    try {
      await loadHistory(historyOptions)
    } catch (err) {
      // Profile was already updated from the authoritative feedback response.
      // Keep the profile and expose a history-specific error.
      error.value = toStyleError(err, DEFAULT_HISTORY_ERROR)
    }
  }

  /**
   * Resets style adaptation to defaults via POST /api/style/reset.
   * Applies the returned default profile and refreshes history.
   */
  async function resetStyleToDefaults(
    historyOptions: { limit?: number; offset?: number } = {},
  ): Promise<StyleResetResponse> {
    error.value = null
    beginRequest()
    try {
      const response = await resetStyleApi()
      applyProfile(response.profile)

      try {
        const historyResponse = await listStyleHistory(historyOptions)
        history.value = historyResponse.items.slice()
        historyTotal.value = historyResponse.total
      } catch (historyErr) {
        // Reset already succeeded and profile is authoritative; keep it.
        error.value = toStyleError(historyErr, DEFAULT_HISTORY_ERROR)
      }

      return response
    } catch (err) {
      error.value = toStyleError(err, DEFAULT_RESET_ERROR)
      throw err
    } finally {
      endRequest()
    }
  }

  function reset(): void {
    profile.value = null
    history.value = []
    historyTotal.value = 0
    pendingRequests.value = 0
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
    loadProfile,
    loadHistory,
    refresh,
    applyFeedbackResult,
    resetStyleToDefaults,
    reset,
  }
})
