/**
 * News API client for real RSS sources and cached news items.
 * Backend routes: /api/characters/{character_id}/news...
 */

import { apiGet, apiPost, apiRequest } from './client'
import type {
  NewsListResponse,
  NewsRefreshRequest,
  NewsRefreshResponse,
  NewsSource,
  NewsSourceCreateRequest,
  NewsSourceListResponse,
  NewsSourceUpdateRequest,
} from '@/types/news'

function newsBasePath(characterId: string): string {
  return `/api/characters/${encodeURIComponent(characterId)}/news`
}

function newsSourcesPath(characterId: string): string {
  return `${newsBasePath(characterId)}/sources`
}

function newsSourcePath(characterId: string, sourceId: string): string {
  return `${newsSourcesPath(characterId)}/${encodeURIComponent(sourceId)}`
}

/** GET /api/characters/{character_id}/news - list cached real news items (never fictional stories). */
export function listNews(characterId: string, limit?: number): Promise<NewsListResponse> {
  const query = limit === undefined ? '' : `?limit=${encodeURIComponent(String(limit))}`
  return apiGet<NewsListResponse>(`${newsBasePath(characterId)}${query}`)
}

/** POST /api/characters/{character_id}/news/refresh - refresh all sources or one source when source_id is provided. */
export function refreshNews(
  characterId: string,
  request: NewsRefreshRequest = {},
): Promise<NewsRefreshResponse> {
  return apiPost<NewsRefreshResponse>(`${newsBasePath(characterId)}/refresh`, request)
}

/** GET /api/characters/{character_id}/news/sources - list configured RSS/Atom news sources. */
export function listNewsSources(characterId: string): Promise<NewsSourceListResponse> {
  return apiGet<NewsSourceListResponse>(newsSourcesPath(characterId))
}

/** POST /api/characters/{character_id}/news/sources - create a news source. */
export function createNewsSource(
  characterId: string,
  request: NewsSourceCreateRequest,
): Promise<NewsSource> {
  return apiPost<NewsSource>(newsSourcesPath(characterId), request)
}

/** PATCH /api/characters/{character_id}/news/sources/{source_id} - update a news source. */
export function updateNewsSource(
  characterId: string,
  sourceId: string,
  request: NewsSourceUpdateRequest,
): Promise<NewsSource> {
  return apiRequest<NewsSource>(newsSourcePath(characterId, sourceId), {
    method: 'PATCH',
    body: request,
  })
}

/** DELETE /api/characters/{character_id}/news/sources/{source_id} - delete a news source and its cached items. */
export function deleteNewsSource(characterId: string, sourceId: string): Promise<void> {
  return apiRequest<void>(newsSourcePath(characterId, sourceId), {
    method: 'DELETE',
    emptyResponse: true,
  })
}
