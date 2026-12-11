/**
 * Characters API client.
 * Paths match specs/008 contracts/characters-api.md.
 */

import { apiGet, apiPost, apiRequest } from './client'
import type {
  CharacterCreateRequest,
  CharacterListResponse,
  CharacterResponse,
  CharacterUpdateRequest,
} from '@/types/character'
import type {
  LoreSuggestionAcceptResponse,
  LoreSuggestionGenerateRequest,
  LoreSuggestionListResponse,
  LoreSuggestionResponse,
} from '@/types/loreSuggestion'

const CHARACTERS_PATH = '/api/characters'

function characterPath(characterId: string): string {
  return `${CHARACTERS_PATH}/${encodeURIComponent(characterId)}`
}

function loreSuggestionsPath(characterId: string): string {
  return `${characterPath(characterId)}/lore-suggestions`
}

/** GET /api/characters - list characters. */
export function listCharacters(): Promise<CharacterListResponse> {
  return apiGet<CharacterListResponse>(CHARACTERS_PATH)
}

/** GET /api/characters/{character_id} - get a character. */
export function getCharacter(characterId: string): Promise<CharacterResponse> {
  return apiGet<CharacterResponse>(characterPath(characterId))
}

/** POST /api/characters - create a character. */
export function createCharacter(payload: CharacterCreateRequest): Promise<CharacterResponse> {
  return apiPost<CharacterResponse>(CHARACTERS_PATH, payload)
}

/** PATCH /api/characters/{character_id} - update a character. */
export function updateCharacter(
  characterId: string,
  payload: CharacterUpdateRequest,
): Promise<CharacterResponse> {
  return apiRequest<CharacterResponse>(characterPath(characterId), {
    method: 'PATCH',
    body: payload,
  })
}

/** DELETE /api/characters/{character_id} - delete a character and related data. */
export function deleteCharacter(characterId: string): Promise<void> {
  return apiRequest<void>(characterPath(characterId), {
    method: 'DELETE',
    emptyResponse: true,
  })
}

/** GET /api/characters/{character_id}/lore-suggestions - list lore suggestions. */
export function listLoreSuggestions(characterId: string): Promise<LoreSuggestionListResponse> {
  return apiGet<LoreSuggestionListResponse>(loreSuggestionsPath(characterId))
}

/** POST /api/characters/{character_id}/lore-suggestions - generate a lore suggestion. */
export function generateLoreSuggestion(
  characterId: string,
  payload: LoreSuggestionGenerateRequest = {},
): Promise<LoreSuggestionResponse> {
  return apiPost<LoreSuggestionResponse>(loreSuggestionsPath(characterId), payload)
}

/** POST /api/characters/{character_id}/lore-suggestions/{suggestion_id}/accept. */
export function acceptLoreSuggestion(
  characterId: string,
  suggestionId: string,
): Promise<LoreSuggestionAcceptResponse> {
  return apiPost<LoreSuggestionAcceptResponse>(
    `${loreSuggestionsPath(characterId)}/${encodeURIComponent(suggestionId)}/accept`,
  )
}

/** POST /api/characters/{character_id}/lore-suggestions/{suggestion_id}/reject. */
export function rejectLoreSuggestion(
  characterId: string,
  suggestionId: string,
): Promise<LoreSuggestionResponse> {
  return apiPost<LoreSuggestionResponse>(
    `${loreSuggestionsPath(characterId)}/${encodeURIComponent(suggestionId)}/reject`,
  )
}
