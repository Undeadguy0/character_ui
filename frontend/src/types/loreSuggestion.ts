/**
 * Lore suggestion API types mirroring specs/008 contracts/characters-api.md.
 * Field names use API snake_case for fidelity with JSON payloads.
 */

import type { Character, CharacterFriendInput } from './character'

export type LoreSuggestionStatus = 'pending' | 'accepted' | 'rejected'

/** Partial character/profile fields that a lore suggestion may propose. */
export interface LoreSuggestionFields {
  name?: string
  system_prompt?: string
  backstory?: string | null
  lore?: string | null
  city?: string | null
  country?: string | null
  friends?: CharacterFriendInput[]
  [key: string]: unknown
}

export interface LoreSuggestion {
  id: string
  character_id: string
  status: LoreSuggestionStatus
  reason: string
  proposed_fields: LoreSuggestionFields
  current_fields: LoreSuggestionFields
  created_at: string
  decided_at: string | null
}

export interface LoreSuggestionResponse {
  suggestion: LoreSuggestion
}

export interface LoreSuggestionListResponse {
  items: LoreSuggestion[]
}

export interface LoreSuggestionAcceptResponse {
  suggestion: LoreSuggestion
  character: Character
}

export interface LoreSuggestionGenerateRequest {
  source_message_id?: string
  focus?: string
}
