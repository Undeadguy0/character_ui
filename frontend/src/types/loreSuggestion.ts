/**
 * Lore suggestion API types mirroring specs/009-finish-multi-character/contracts/lore-suggestions-api.md.
 * Field names use API snake_case for fidelity with JSON payloads.
 */

import type { Character } from './character'

/** Lifecycle status of a lore/profile suggestion. */
export type LoreSuggestionStatus = 'pending' | 'accepted' | 'rejected'

/**
 * Whitelisted character profile fields a suggestion may propose.
 * Kept as a string record so the type stays aligned with the API
 * while remaining tolerant to backend-side whitelist evolution.
 */
export type LoreSuggestionFields = Partial<
  Record<'name' | 'system_prompt' | 'backstory' | 'lore' | 'city' | 'country', string>
> &
  Record<string, string>

/** A single lore/profile update suggestion for a character. */
export interface LoreSuggestion {
  id: string
  character_id: string
  status: LoreSuggestionStatus
  /** Proposed field values (whitelisted profile/lore fields only). */
  proposed_fields: LoreSuggestionFields
  /** Snapshot of current field values at suggestion/decision time. */
  current_fields: LoreSuggestionFields
  /** Human-readable reason or summary for the suggestion. */
  reason: string | null
  /** Message that triggered generation, when the suggestion came from a message. */
  source_message_id?: string | null
  created_at: string
  decided_at: string | null
  /** Who recorded the decision, when known. */
  applied_by?: string | null
}

/** Request body for generating a lore suggestion (no required fields per 009 contract). */
export type LoreSuggestionGenerateRequest = Record<string, unknown>

/** Response containing a single lore suggestion. */
export interface LoreSuggestionResponse {
  suggestion: LoreSuggestion
}

/** Response from accepting a lore suggestion. */
export interface LoreSuggestionAcceptResponse {
  suggestion: LoreSuggestion
  /** Optionally included updated character payload. */
  character?: Character
}

/** Response containing a list of lore suggestions (newest-first). */
export interface LoreSuggestionListResponse {
  items: LoreSuggestion[]
}
