/**
 * Character API types mirroring specs/008 contracts/characters-api.md.
 * Field names use API snake_case for fidelity with JSON payloads.
 */

export interface CharacterFriend {
  id: string
  name: string
  relationship: string
  notes: string
}

export interface CharacterFriendInput {
  /** Existing friend id when updating/replacing a known friend. */
  id?: string
  name: string
  relationship: string
  notes?: string | null
}

export interface Character {
  id: string
  name: string
  system_prompt: string
  backstory: string | null
  lore: string | null
  city: string | null
  country: string | null
  friends: CharacterFriend[]
  created_at: string
  updated_at: string
}

export interface CharacterListResponse {
  items: Character[]
}

export interface CharacterResponse {
  character: Character
}

export interface CharacterCreateRequest {
  name: string
  system_prompt?: string
  backstory?: string | null
  lore?: string | null
  city?: string | null
  country?: string | null
  friends?: CharacterFriendInput[]
}

export interface CharacterUpdateRequest {
  name?: string
  system_prompt?: string
  backstory?: string | null
  lore?: string | null
  city?: string | null
  country?: string | null
  friends?: CharacterFriendInput[]
}
