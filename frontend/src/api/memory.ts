/**
 * Memory API client for active memory facts.
 * Backend routes: /api/characters/{character_id}/memory...
 */

import { apiGet, apiRequest } from './client'
import type { MemoryListResponse } from '@/types/memory'

function memoryBasePath(characterId: string): string {
  return `/api/characters/${encodeURIComponent(characterId)}/memory`
}

function memoryFactPath(characterId: string, factId: string): string {
  return `${memoryBasePath(characterId)}/facts/${encodeURIComponent(factId)}`
}

/** GET /api/characters/{character_id}/memory/facts - list active memory facts for a character. */
export function listMemoryFacts(
  characterId: string,
  limit?: number,
): Promise<MemoryListResponse> {
  const query = limit === undefined ? '' : `?limit=${encodeURIComponent(String(limit))}`
  return apiGet<MemoryListResponse>(`${memoryBasePath(characterId)}/facts${query}`)
}

/** DELETE /api/characters/{character_id}/memory/facts/{fact_id} - remove a fact from active memory. */
export function deleteMemoryFact(characterId: string, factId: string): Promise<void> {
  return apiRequest<void>(memoryFactPath(characterId, factId), {
    method: 'DELETE',
    emptyResponse: true,
  })
}
