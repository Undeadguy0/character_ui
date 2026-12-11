/**
 * Memory API types mirroring backend/app/schemas/memory.py and ui-api.md.
 * Field names use API snake_case for fidelity with JSON payloads.
 */

export type MemorySubjectType = 'user' | 'character' | 'friend'

/** Active memory fact returned by the memory API. */
export interface MemoryFact {
  id: string
  subject_type: MemorySubjectType
  /** Name/label of the subject (user, character, or friend). */
  subject_name: string
  /** The remembered fact text. */
  content: string
  /** Importance in [0, 1]. */
  importance: number
  /** User message id of the exchange that produced/last confirmed the fact. */
  source_message_id?: string | null
  /** ISO-8601 UTC timestamps. */
  created_at: string
  updated_at: string
  last_seen_at: string
}

/** Wrapper returned by GET /api/memory. */
export interface MemoryListResponse {
  items: MemoryFact[]
}
