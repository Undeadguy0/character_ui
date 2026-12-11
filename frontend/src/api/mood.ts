/**
 * Mood API client for current mood state and mood journal.
 * Backend routes: /api/characters/{character_id}/mood...
 */

import { apiGet } from './client'
import type { MoodJournalResponse, MoodStateResponse } from '@/types/mood'

function moodBasePath(characterId: string): string {
  return `/api/characters/${encodeURIComponent(characterId)}/mood`
}

/** GET /api/characters/{character_id}/mood - current character mood after time-based settling. */
export function getMood(characterId: string): Promise<MoodStateResponse> {
  return apiGet<MoodStateResponse>(moodBasePath(characterId))
}

/** GET /api/characters/{character_id}/mood/journal - newest-first mood change entries. */
export function listMoodJournal(
  characterId: string,
  limit?: number,
): Promise<MoodJournalResponse> {
  const query = limit === undefined ? '' : `?limit=${encodeURIComponent(String(limit))}`
  return apiGet<MoodJournalResponse>(`${moodBasePath(characterId)}/journal${query}`)
}
