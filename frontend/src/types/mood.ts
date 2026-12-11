/**
 * Mood API types mirroring backend/app/schemas/mood.py and ui-api.md.
 * Field names use API snake_case for fidelity with JSON payloads.
 */

export type MoodAxis =
  | 'joy'
  | 'anger'
  | 'sadness'
  | 'fear'
  | 'interest'
  | 'trust'

/** Canonical change-cause set (DECISIONS.md #8 / mood-api.yaml). */
export type EmotionLogSourceType =
  | 'user_message'
  | 'character_message'
  | 'life_event'
  | 'news_reaction'
  | 'system'

/** Current mood vector (E_i) for the six emotion axes, each in [0, 1]. */
export interface MoodValues {
  joy: number
  anger: number
  sadness: number
  fear: number
  interest: number
  trust: number
}

/** Current character mood after time-based settling toward baseline. */
export interface MoodState {
  character_id: string
  values: MoodValues
  /** ISO-8601 UTC timestamp of last decay/update application. */
  updated_at: string
}

/** Wrapper returned by GET /api/mood. */
export interface MoodStateResponse {
  mood: MoodState
}

/** One journal row for a single axis change (GET /api/mood/journal item). */
export interface EmotionLogEntry {
  id: string
  character_id: string
  /** User message that caused the change, when applicable. */
  message_id?: string | null
  source_type: EmotionLogSourceType
  axis: MoodAxis
  /** Actual applied change (after weighting/sensitivity/saturation). */
  delta_applied: number
  /** Confidence in [0, 1]. */
  confidence: number
  /** Human-readable cause of the change. */
  reason: string
  evaluator_provider?: string | null
  /** ISO-8601 UTC timestamp. */
  created_at: string
}

/** Wrapper returned by GET /api/mood/journal (newest-first items). */
export interface MoodJournalResponse {
  items: EmotionLogEntry[]
}
