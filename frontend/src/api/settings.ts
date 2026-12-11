/**
 * Settings API client (non-secret read/update only).
 * Backend routes: GET/PUT /api/settings (see ui-api.md contract).
 *
 * Security: responses contain configured booleans only; secret values are never
 * requested back. Write-only `api_key` inputs may be sent in update requests.
 */

import { apiGet, apiRequest } from './client'
import type { SettingsResponse, SettingsUpdateRequest } from '@/types/settings'

const SETTINGS_PATH = '/api/settings'

/** GET /api/settings - load non-secret settings and secret-configured flags. */
export function getSettings(): Promise<SettingsResponse> {
  return apiGet<SettingsResponse>(SETTINGS_PATH)
}

/**
 * PUT /api/settings - update non-secret settings and optionally replace secrets.
 * The response never includes secret values.
 */
export function updateSettings(request: SettingsUpdateRequest): Promise<SettingsResponse> {
  return apiRequest<SettingsResponse>(SETTINGS_PATH, {
    method: 'PUT',
    body: request,
  })
}
