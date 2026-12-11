/**
 * Style API types mirroring backend/app/schemas/style.py and ui-api.md.
 * Field names use API snake_case for fidelity with JSON payloads.
 */

export type FeedbackValue = 'up' | 'down'

export type StyleTrigger =
  | 'feedback_positive'
  | 'feedback_negative'
  | 'explicit_request'
  | 'reset'
  | 'system_rule'

export type StyleParameterName =
  | 'initiative'
  | 'verbosity'
  | 'formality'
  | 'humor'
  | 'topic_focus'

/** Current value and corridor metadata for one style parameter. */
export interface StyleParameter {
  /** Current effective parameter value. */
  value: number
  /** Minimum allowed value (corridor lower bound). */
  min: number
  /** Maximum allowed value (corridor upper bound). */
  max: number
  /** Default value restored by reset. */
  default: number
}

/** Current style profile with bounded parameters and adaptation overrides. */
export interface StyleProfile {
  /** Character the style profile belongs to. */
  character_id: string
  /** Style parameters keyed by name (value, corridor bounds, default). */
  parameters: Record<StyleParameterName, StyleParameter>
  /**
   * Per-axis sensitivity (s_i) overrides.
   * Empty means profile defaults apply.
   */
  sensitivity_overrides: Record<string, number>
  /**
   * Per-axis half-life (h_i) overrides in hours.
   * Empty means profile defaults apply.
   */
  half_life_overrides: Record<string, number>
  /** ISO-8601 UTC timestamp when the style profile was last updated. */
  updated_at: string
}

/** Wrapper/shape returned by GET /api/style. */
export interface StyleProfileResponse {
  character_id: string
  parameters: Record<StyleParameterName, StyleParameter>
  sensitivity_overrides: Record<string, number>
  half_life_overrides: Record<string, number>
  updated_at: string
}

/** Auditable history entry for a style adaptation change. */
export interface StyleChangeEvent {
  /** Style change event identifier (UUID). */
  id: string
  /** ISO-8601 UTC timestamp when the change event was recorded. */
  created_at: string
  /** What caused the style change. */
  trigger: StyleTrigger
  /** Human-readable reason for the change. */
  reason: string
  /** Target character message ID for feedback-triggered changes. */
  message_id?: string | null
  /**
   * Affected parameter name (e.g. humor, verbosity) or a synthetic key
   * such as s_i.* / h_i.* / * for reset.
   */
  parameter: string
  /** Previous value before the change, when available. */
  old_value?: number | string | null
  /** New value after the change, when available. */
  new_value?: number | string | null
  /** Whether the change was actually applied (false for no-op/blocked). */
  applied: boolean
}

/** Wrapper returned by GET /api/style/history (newest first). */
export interface StyleHistoryResponse {
  items: StyleChangeEvent[]
  /** Total number of matching history events. */
  total: number
}

/** Request body for POST /api/style/feedback. */
export interface StyleFeedbackRequest {
  /** Character message receiving feedback. */
  message_id: string
  /** Feedback value: 'up' or 'down'. */
  value: FeedbackValue
}

/** One applied (or attempted) parameter change returned by style mutations. */
export interface StyleAppliedChange {
  /** Name of the affected style parameter. */
  parameter: string
  /** Previous parameter value. */
  old_value?: number | string | null
  /** New parameter value after the change. */
  new_value?: number | string | null
  /** Human-readable reason for this change. */
  reason: string
}

/** Response returned by POST /api/style/feedback. */
export interface StyleFeedbackResponse {
  /** Whether the feedback was accepted. */
  accepted: boolean
  /** Character message that received feedback. */
  message_id: string
  /** Feedback value that was recorded. */
  value: FeedbackValue
  /** Parameter changes applied as a result of the feedback. */
  applied_changes: StyleAppliedChange[]
  /** Current style profile after applying feedback. */
  profile: StyleProfileResponse
}

/** Request body for POST /api/style/requests. */
export interface StyleRequestRequest {
  /** Explicit natural-language style request from the user. */
  text: string
}

/** Response returned by POST /api/style/requests. */
export interface StyleRequestResponse {
  /** Whether the request was accepted. */
  accepted: boolean
  /** Original explicit style request text. */
  request_text: string
  /**
   * Parameter changes applied for the request.
   * Empty when no supported change was applicable.
   */
  applied_changes: StyleAppliedChange[]
  /** Current style profile after processing the request. */
  profile: StyleProfileResponse
}

/** Summary of the reset event returned by POST /api/style/reset. */
export interface StyleResetEvent {
  /** Reset trigger marker. */
  trigger: 'reset'
  /** Human-readable reason for the reset. */
  reason: string
  /** Whether the reset was applied. */
  applied: boolean
}

/** Response returned by POST /api/style/reset. */
export interface StyleResetResponse {
  /** Whether the profile was reset to defaults. */
  reset: boolean
  /** Style profile after reset (default values). */
  profile: StyleProfileResponse
  /** Recorded reset event summary. */
  event: StyleResetEvent
}
