/**
 * Lore suggestions API client.
 * Character-scoped routes match specs/009-finish-multi-character/contracts/lore-suggestions-api.md.
 */

import { apiGet, apiPost } from './client'
import type {
  LoreSuggestionAcceptResponse,
  LoreSuggestionListResponse,
  LoreSuggestionResponse,
  LoreSuggestionStatus,
} from '@/types/loreSuggestion'

function loreSuggestionsPath(characterId: string): string {
  return `/api/characters/${encodeURIComponent(characterId)}/lore-suggestions`
}

function loreSuggestionPath(characterId: string, suggestionId: string): string {
  return `${loreSuggestionsPath(characterId)}/${encodeURIComponent(suggestionId)}`
}

/** GET /api/characters/{character_id}/lore-suggestions - list lore suggestions (newest-first). */
export function listLoreSuggestions(
  characterId: string,
  status?: LoreSuggestionStatus,
): Promise<LoreSuggestionListResponse> {
  const query = status ? `?status=${encodeURIComponent(status)}` : ''
  return apiGet<LoreSuggestionListResponse>(`${loreSuggestionsPath(characterId)}${query}`)
}

/** POST /api/characters/{character_id}/lore-suggestions - explicitly generate a lore suggestion. */
export function generateLoreSuggestion(characterId: string): Promise<LoreSuggestionResponse> {
  return apiPost<LoreSuggestionResponse>(loreSuggestionsPath(characterId))
}

/** POST /api/characters/{character_id}/lore-suggestions/{suggestion_id}/accept - apply a pending suggestion. */
export function acceptLoreSuggestion(
  characterId: string,
  suggestionId: string,
): Promise<LoreSuggestionAcceptResponse> {
  return apiPost<LoreSuggestionAcceptResponse>(`${loreSuggestionPath(characterId, suggestionId)}/accept`)
}

/** POST /api/characters/{character_id}/lore-suggestions/{suggestion_id}/reject - reject a pending suggestion. */
export function rejectLoreSuggestion(
  characterId: string,
  suggestionId: string,
): Promise<LoreSuggestionResponse> {
  return apiPost<LoreSuggestionResponse>(`${loreSuggestionPath(characterId, suggestionId)}/reject`)
}
