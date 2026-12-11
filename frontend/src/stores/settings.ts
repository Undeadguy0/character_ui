import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { getSafeErrorMessage } from '@/api/client'
import { getSettings, updateSettings } from '@/api/settings'
import type {
  EvaluatorSettingsUpdateRequest,
  LlmSettingsUpdateRequest,
  SettingsResponse,
  SettingsUpdateRequest,
} from '@/types/settings'

const DEFAULT_LOAD_ERROR = 'Не удалось загрузить настройки. Попробуйте ещё раз.'
const DEFAULT_SAVE_ERROR = 'Не удалось сохранить настройки. Попробуйте ещё раз.'

function toSettingsError(err: unknown, fallback: string): string {
  return getSafeErrorMessage(err, fallback)
}

function createDefaultLlmDraft(): LlmSettingsUpdateRequest {
  return {
    provider_kind: 'openai_compatible',
    base_url: null,
    model: '',
  }
}

function createDefaultEvaluatorDraft(): EvaluatorSettingsUpdateRequest {
  return {
    provider_kind: 'jev',
    display_name: 'Jev',
    enabled: true,
  }
}

function normalizeBaseUrl(value: string | null | undefined): string | null {
  const trimmed = value?.trim() ?? ''
  return trimmed.length > 0 ? trimmed : null
}

/**
 * Settings store.
 *
 * Holds non-secret settings loaded from the API and editable draft values for
 * the settings form. Secret inputs are write-only local state: they are never
 * populated from server responses and are cleared after a successful save.
 */
export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<SettingsResponse | null>(null)
  const isLoading = ref(false)
  const isSaving = ref(false)
  const error = ref<string | null>(null)

  // Editable non-secret draft fields (safe to keep in client state).
  const draftLlm = ref<LlmSettingsUpdateRequest>(createDefaultLlmDraft())
  const draftEvaluator = ref<EvaluatorSettingsUpdateRequest>(createDefaultEvaluatorDraft())

  // Write-only secret inputs. Never read from API, never persisted after save.
  const llmApiKeyInput = ref('')
  const evaluatorApiKeyInput = ref('')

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

  function clearSecretInputs(): void {
    llmApiKeyInput.value = ''
    evaluatorApiKeyInput.value = ''
  }

  function syncDraftFromSettings(response: SettingsResponse): void {
    draftLlm.value = {
      provider_kind: response.llm.provider_kind,
      base_url: response.llm.base_url ?? null,
      model: response.llm.model,
    }
    draftEvaluator.value = {
      provider_kind: response.evaluator.provider_kind,
      display_name: response.evaluator.display_name,
      enabled: response.evaluator.enabled,
    }
  }

  function applySettingsResponse(response: SettingsResponse): void {
    settings.value = response
    syncDraftFromSettings(response)
  }

  /**
   * Loads non-secret settings from GET /api/settings.
   * Populates the editable draft from the response. Secret inputs are not
   * touched because the server never returns secret values.
   */
  async function loadSettings(): Promise<SettingsResponse> {
    error.value = null
    isLoading.value = true
    try {
      const response = await getSettings()
      applySettingsResponse(response)
      return response
    } catch (err) {
      error.value = toSettingsError(err, DEFAULT_LOAD_ERROR)
      throw err
    } finally {
      isLoading.value = false
    }
  }

  function buildUpdateRequest(): SettingsUpdateRequest {
    const request: SettingsUpdateRequest = {
      llm: {
        provider_kind: draftLlm.value.provider_kind,
        base_url: normalizeBaseUrl(draftLlm.value.base_url),
        model: draftLlm.value.model.trim(),
      },
      evaluator: {
        provider_kind: draftEvaluator.value.provider_kind,
        display_name: draftEvaluator.value.display_name.trim(),
        enabled: draftEvaluator.value.enabled,
      },
    }

    // Secret fields are write-only: send only when the user entered a new value.
    // Omitted/empty means "keep existing secret unchanged" per API contract.
    const llmKey = llmApiKeyInput.value.trim()
    if (llmKey) {
      request.llm.api_key = llmKey
    }

    const evaluatorKey = evaluatorApiKeyInput.value.trim()
    if (evaluatorKey) {
      request.evaluator.api_key = evaluatorKey
    }

    return request
  }

  /**
   * Saves settings via PUT /api/settings.
   * Sends non-secret draft fields and optional write-only secret replacements.
   * On success, applies the non-secret response and clears secret inputs.
   * On failure, keeps secret inputs so the user can retry without retyping.
   */
  async function saveSettings(): Promise<SettingsResponse> {
    error.value = null
    isSaving.value = true
    try {
      const response = await updateSettings(buildUpdateRequest())
      applySettingsResponse(response)
      clearSecretInputs()
      return response
    } catch (err) {
      error.value = toSettingsError(err, DEFAULT_SAVE_ERROR)
      throw err
    } finally {
      isSaving.value = false
    }
  }

  function reset(): void {
    settings.value = null
    isLoading.value = false
    isSaving.value = false
    error.value = null
    draftLlm.value = createDefaultLlmDraft()
    draftEvaluator.value = createDefaultEvaluatorDraft()
    clearSecretInputs()
  }

  return {
    settings,
    isLoading,
    isSaving,
    error,
    draftLlm,
    draftEvaluator,
    llmApiKeyInput,
    evaluatorApiKeyInput,
    isEmpty,
    llmApiKeyConfigured,
    evaluatorApiKeyConfigured,
    clearError,
    clearSecretInputs,
    loadSettings,
    saveSettings,
    reset,
  }
})
