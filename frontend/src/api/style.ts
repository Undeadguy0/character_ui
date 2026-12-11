/**
 * Style API client for profile, history, feedback, explicit requests, and reset.
 * Backend routes: /api/characters/{character_id}/style...
 */

import { apiGet, apiPost } from './client'
import type {
  StyleFeedbackRequest,
  StyleFeedbackResponse,
  StyleHistoryResponse,
  StyleProfileResponse,
  StyleRequestRequest,
  StyleRequestResponse,
  StyleResetResponse,
} from '@/types/style'

function styleBasePath(characterId: string): string {
  return `/api/characters/${encodeURIComponent(characterId)}/style`
}

/** GET /api/characters/{character_id}/style - current style profile with effective values and corridors. */
export function getStyleProfile(characterId: string): Promise<StyleProfileResponse> {
  return apiGet<StyleProfileResponse>(styleBasePath(characterId))
}

/** GET /api/characters/{character_id}/style/history - newest-first style change history. */
export function listStyleHistory(
  characterId: string,
  options: { limit?: number; offset?: number } = {},
): Promise<StyleHistoryResponse> {
  const params = new URLSearchParams()
  if (options.limit !== undefined) params.set('limit', String(options.limit))
  if (options.offset !== undefined) params.set('offset', String(options.offset))
  const query = params.size > 0 ? `?${params.toString()}` : ''
  return apiGet<StyleHistoryResponse>(`${styleBasePath(characterId)}/history${query}`)
}

/** POST /api/characters/{character_id}/style/feedback - record thumbs up/down and apply bounded adaptation. */
export function submitStyleFeedback(
  characterId: string,
  request: StyleFeedbackRequest,
): Promise<StyleFeedbackResponse> {
  return apiPost<StyleFeedbackResponse>(`${styleBasePath(characterId)}/feedback`, request)
}

/** POST /api/characters/{character_id}/style/requests - apply an explicit natural-language style request. */
export function submitStyleRequest(
  characterId: string,
  request: StyleRequestRequest,
): Promise<StyleRequestResponse> {
  return apiPost<StyleRequestResponse>(`${styleBasePath(characterId)}/requests`, request)
}

/** POST /api/characters/{character_id}/style/reset - reset style adaptation to defaults. */
export function resetStyle(characterId: string): Promise<StyleResetResponse> {
  return apiPost<StyleResetResponse>(`${styleBasePath(characterId)}/reset`)
}
