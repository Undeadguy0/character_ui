/**
 * Memory API client for active memory facts.
 * Backend routes: GET /api/memory, DELETE /api/memory/{fact_id}.
 */

import { apiGet, apiRequest } from './client'
import type { MemoryListResponse } from '@/types/memory'

const MEMORY_PATH = '/api/memory'

function memoryFactPath(factId: string): string {
  return `${MEMORY_PATH}/${encodeURIComponent(factId)}`
}

/** GET /api/memory - list active memory facts for the default character. */
export function listMemoryFacts(limit?: number): Promise<MemoryListResponse> {
  const query = limit === undefined ? '' : `?limit=${encodeURIComponent(String(limit))}`
  return apiGet<MemoryListResponse>(`${MEMORY_PATH}${query}`)
}

/** DELETE /api/memory/{factId} - remove a fact from active memory. */
export function deleteMemoryFact(factId: string): Promise<void> {
  return apiRequest<void>(memoryFactPath(factId), {
    method: 'DELETE',
    emptyResponse: true,
  })
}
