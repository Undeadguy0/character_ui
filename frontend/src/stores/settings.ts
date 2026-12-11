import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { SettingsResponse } from '@/types/settings'

/**
 * Settings store skeleton.
 *
 * Holds non-secret settings state returned by the API. Secret inputs are
 * write-only and must never be stored as readable values after save; later
 * phases should keep them as local form inputs and clear them on success.
 */
export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<SettingsResponse | null>(null)
  const isLoading = ref(false)
  const isSaving = ref(false)
  const error = ref<string | null>(null)

  const isEmpty = computed(() => !isLoading.value && settings.value === null)
  const llmApiKeyConfigured = computed(
    () => settings.value?.llm.api_key_configured ?? false,
  )
  const evaluatorApiKeyConfigured = computed(
    () => settings.value?.evaluator.api_key_configured ?? false,
  )

  function clearError(): void {
    error.value = null
  }

  function reset(): void {
    settings.value = null
    isLoading.value = false
    isSaving.value = false
    error.value = null
  }

  return {
    settings,
    isLoading,
    isSaving,
    error,
    isEmpty,
    llmApiKeyConfigured,
    evaluatorApiKeyConfigured,
    clearError,
    reset,
  }
})
