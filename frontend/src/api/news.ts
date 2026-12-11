/**
 * News API client for real RSS sources and cached news items.
 * Backend routes: /api/news, /api/news/refresh, /api/news/sources...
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

const NEWS_PATH = '/api/news'
const NEWS_SOURCES_PATH = '/api/news/sources'

function newsSourcePath(sourceId: string): string {
  return `${NEWS_SOURCES_PATH}/${encodeURIComponent(sourceId)}`
}

/** GET /api/news - list cached real news items (never fictional stories). */
export function listNews(limit?: number): Promise<NewsListResponse> {
  const query = limit === undefined ? '' : `?limit=${encodeURIComponent(String(limit))}`
  return apiGet<NewsListResponse>(`${NEWS_PATH}${query}`)
}

/** POST /api/news/refresh - refresh all sources or one source when source_id is provided. */
export function refreshNews(request: NewsRefreshRequest = {}): Promise<NewsRefreshResponse> {
  return apiPost<NewsRefreshResponse>(`${NEWS_PATH}/refresh`, request)
}

/** GET /api/news/sources - list configured RSS/Atom news sources. */
export function listNewsSources(): Promise<NewsSourceListResponse> {
  return apiGet<NewsSourceListResponse>(NEWS_SOURCES_PATH)
}

/** POST /api/news/sources - create a news source. */
export function createNewsSource(request: NewsSourceCreateRequest): Promise<NewsSource> {
  return apiPost<NewsSource>(NEWS_SOURCES_PATH, request)
}

/** PATCH /api/news/sources/{sourceId} - update a news source. */
export function updateNewsSource(
  sourceId: string,
  request: NewsSourceUpdateRequest,
): Promise<NewsSource> {
  return apiRequest<NewsSource>(newsSourcePath(sourceId), {
    method: 'PATCH',
    body: request,
  })
}

/** DELETE /api/news/sources/{sourceId} - delete a news source and its cached items. */
export function deleteNewsSource(sourceId: string): Promise<void> {
  return apiRequest<void>(newsSourcePath(sourceId), {
    method: 'DELETE',
    emptyResponse: true,
  })
}
