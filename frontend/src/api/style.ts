/**
 * Style API client for profile, history, feedback, explicit requests, and reset.
 * Backend routes: /api/style...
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

const STYLE_PATH = '/api/style'

/** GET /api/style - current style profile with effective values and corridors. */
export function getStyleProfile(): Promise<StyleProfileResponse> {
  return apiGet<StyleProfileResponse>(STYLE_PATH)
}

/** GET /api/style/history - newest-first style change history. */
export function listStyleHistory(
  options: { limit?: number; offset?: number } = {},
): Promise<StyleHistoryResponse> {
  const params = new URLSearchParams()
  if (options.limit !== undefined) params.set('limit', String(options.limit))
  if (options.offset !== undefined) params.set('offset', String(options.offset))
  const query = params.size > 0 ? `?${params.toString()}` : ''
  return apiGet<StyleHistoryResponse>(`${STYLE_PATH}/history${query}`)
}

/** POST /api/style/feedback - record thumbs up/down and apply bounded adaptation. */
export function submitStyleFeedback(
  request: StyleFeedbackRequest,
): Promise<StyleFeedbackResponse> {
  return apiPost<StyleFeedbackResponse>(`${STYLE_PATH}/feedback`, request)
}

/** POST /api/style/requests - apply an explicit natural-language style request. */
export function submitStyleRequest(
  request: StyleRequestRequest,
): Promise<StyleRequestResponse> {
  return apiPost<StyleRequestResponse>(`${STYLE_PATH}/requests`, request)
}

/** POST /api/style/reset - reset style adaptation to defaults. */
export function resetStyle(): Promise<StyleResetResponse> {
  return apiPost<StyleResetResponse>(`${STYLE_PATH}/reset`)
}
