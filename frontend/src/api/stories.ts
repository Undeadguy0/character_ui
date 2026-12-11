/**
 * Stories API client for character-scoped fictional life timeline.
 * Backend routes: /api/characters/{character_id}/stories...
 */

import { apiGet, apiPost } from './client'

/** A fictional life-story timeline entry for a character. */
export interface StoryEvent {
  /** Story event identifier (UUID). */
  id: string
  /** Character the story belongs to. */
  character_id: string
  /** ISO-8601 timestamp when the fictional event happened. */
  happened_at: string
  /** ISO-8601 start of the processed interaction gap, when available. */
  gap_start_at?: string | null
  /** ISO-8601 end of the processed interaction gap, when available. */
  gap_end_at?: string | null
  /** Short human-readable story title. */
  title: string
  /** Fictional story text. */
  content: string
  /** Always true. Timeline stories are fictional, not news. */
  is_fiction: true
  /** Friends or subjects mentioned in the story. */
  participants: string[]
  /** Present when an intentional contradiction was explained in-story. */
  contradiction_note?: string | null
  /** Optional summary of the story's mood effect. */
  mood_effect_summary?: string | null
  /** ISO-8601 timestamp when the timeline entry was stored. */
  created_at: string
}

/** Wrapper returned by GET /api/characters/{character_id}/stories. */
export interface StoryTimelineResponse {
  items: StoryEvent[]
}

/** Optional request body for POST /api/characters/{character_id}/stories/generate. */
export interface StoryGenerateRequest {
  /** Optional test/debug override for current time (UTC ISO-8601). */
  now?: string | null
}

/** Result returned by POST /api/characters/{character_id}/stories/generate. */
export interface StoryGenerateResponse {
  /** Number of newly stored timeline entries. */
  created: number
  /**
   * Reason generation was skipped (e.g. no_previous_interaction, gap_too_small,
   * already_processed). Null when generation ran.
   */
  skipped_reason?: string | null
  /** Newly created timeline entries (empty when skipped/none). */
  items: StoryEvent[]
}

function storiesBasePath(characterId: string): string {
  return `/api/characters/${encodeURIComponent(characterId)}/stories`
}

/** GET /api/characters/{character_id}/stories - list character fictional timeline. */
export function listStories(
  characterId: string,
  limit?: number,
): Promise<StoryTimelineResponse> {
  const query = limit === undefined ? '' : `?limit=${encodeURIComponent(String(limit))}`
  return apiGet<StoryTimelineResponse>(`${storiesBasePath(characterId)}${query}`)
}

/** POST /api/characters/{character_id}/stories/generate - generate new timeline stories for a character. */
export function generateStories(
  characterId: string,
  request: StoryGenerateRequest = {},
): Promise<StoryGenerateResponse> {
  return apiPost<StoryGenerateResponse>(`${storiesBasePath(characterId)}/generate`, request)
}
