/**
 * Settings API types mirroring specs/006-web-interface/contracts/ui-api.md.
 *
 * Security contract:
 * - Response types expose only non-secret fields and `*_api_key_configured` booleans.
 * - Secret values are write-only request inputs (`api_key`) and MUST NEVER appear
 *   in response/state types.
 * - Frontend code should clear secret inputs after a successful save.
 */

export type LlmProviderKind = 'openai_compatible'

/**
 * Evaluator provider kinds supported by the settings contract.
 * The backend may accept a configured subset; unknown kinds are validation errors.
 */
export type EvaluatorProviderKind =
  | 'jev'
  | 'http_json'
  | 'openai_compatible'
  | 'rule_based'
  | 'neutral'

/** Where secrets are stored (server-side only). */
export type SecretsStorageMode = 'env_write_only'

/** Non-secret LLM settings returned by GET/PUT /api/settings. */
export interface LlmSettingsResponse {
  provider_kind: LlmProviderKind
  /** Optional base URL for an OpenAI-compatible provider. */
  base_url?: string | null
  /** Model identifier/name. */
  model: string
  /** Whether an LLM API key is configured server-side (secret value is never returned). */
  api_key_configured: boolean
}

/** Non-secret evaluator settings returned by GET/PUT /api/settings. */
export interface EvaluatorSettingsResponse {
  provider_kind: EvaluatorProviderKind
  /** Human-readable evaluator name shown in the UI. */
  display_name: string
  /** Whether evaluator-based scoring is enabled. */
  enabled: boolean
  /**
   * Whether an evaluator API key is configured server-side
   * (secret value is never returned).
   */
  api_key_configured: boolean
}

/** UI-facing settings metadata returned by the API. */
export interface SettingsUiMeta {
  /** Indicates secret fields are write-only and never echoed back. */
  secrets_write_only: true
}

/** Response returned by GET /api/settings and PUT /api/settings. */
export interface SettingsResponse {
  llm: LlmSettingsResponse
  evaluator: EvaluatorSettingsResponse
  ui: SettingsUiMeta
  /** ISO-8601 UTC timestamp of the last settings update. */
  updated_at: string
}

/**
 * Write-only LLM settings input for PUT /api/settings.
 * `api_key` is optional: omit/null/empty means "keep existing secret unchanged".
 */
export interface LlmSettingsUpdateRequest {
  provider_kind: LlmProviderKind
  base_url?: string | null
  model: string
  /** Write-only secret input; never returned by the API. */
  api_key?: string | null
}

/**
 * Write-only evaluator settings input for PUT /api/settings.
 * `api_key` is optional: omit/null/empty means "keep existing secret unchanged".
 */
export interface EvaluatorSettingsUpdateRequest {
  provider_kind: EvaluatorProviderKind
  display_name: string
  enabled: boolean
  /** Write-only secret input; never returned by the API. */
  api_key?: string | null
}

/**
 * Request body for PUT /api/settings.
 * Contains non-secret fields plus optional write-only secret replacements.
 */
export interface SettingsUpdateRequest {
  llm: LlmSettingsUpdateRequest
  evaluator: EvaluatorSettingsUpdateRequest
}

/**
 * Local form/view-model state for the settings screen.
 * Secret inputs are client-only and must be cleared after successful save.
 */
export interface SettingsFormState {
  llm: LlmSettingsUpdateRequest
  evaluator: EvaluatorSettingsUpdateRequest
  /** Last known configured status from server (no secret values). */
  llm_api_key_configured: boolean
  evaluator_api_key_configured: boolean
  /** Optional UI/help-text hint; never contains secret material. */
  secrets_storage_mode?: SecretsStorageMode
  /** True while loading/saving/testing settings. */
  isSaving?: boolean
  /** User-safe validation/save error message. */
  errorMessage?: string | null
}

/** Optional safe result for POST /api/settings/evaluator/test (if implemented). */
export interface EvaluatorTestResponse {
  ok: boolean
  /** Normalized evaluator status or short diagnostic label (no secrets). */
  status: string
  /** Optional user-safe message. */
  message?: string | null
}
