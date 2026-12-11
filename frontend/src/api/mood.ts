/**
 * Mood API client for current mood state and mood journal.
 * Backend routes: GET /api/mood, GET /api/mood/journal.
 */

import { apiGet } from './client'
import type { MoodJournalResponse, MoodStateResponse } from '@/types/mood'

const MOOD_PATH = '/api/mood'
const MOOD_JOURNAL_PATH = '/api/mood/journal'

/** GET /api/mood - current character mood after time-based settling. */
export function getMood(): Promise<MoodStateResponse> {
  return apiGet<MoodStateResponse>(MOOD_PATH)
}

/** GET /api/mood/journal - newest-first mood change entries. */
export function listMoodJournal(limit?: number): Promise<MoodJournalResponse> {
  const query = limit === undefined ? '' : `?limit=${encodeURIComponent(String(limit))}`
  return apiGet<MoodJournalResponse>(`${MOOD_JOURNAL_PATH}${query}`)
}
