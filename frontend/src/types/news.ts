/**
 * News API types mirroring backend/app/schemas/news.py and ui-api.md.
 * Field names use API snake_case for fidelity with JSON payloads.
 */

export type NewsScope = 'city' | 'country'

export type NewsSourceStatus = 'ok' | 'error' | 'never_fetched'

/** A cached real-news item returned by the news API. */
export interface NewsItem {
  /** News item identifier (UUID). */
  id: string
  /** Identifier of the source that produced the item. */
  source_id: string
  /** Human-readable name of the news source. */
  source_name: string
  /** Normalized news title. */
  title: string
  /** Normalized plain-text summary or description. */
  summary?: string | null
  /** Direct link to the original news item. */
  original_url: string
  /** ISO-8601 UTC publication time reported by the source. */
  published_at?: string | null
  /** ISO-8601 UTC time when the item was fetched and cached. */
  fetched_at: string
  /** Location scope of the source: city or country. */
  scope: NewsScope
}

/** Wrapper returned by GET /api/news. */
export interface NewsListResponse {
  items: NewsItem[]
}

/** Optional request body for POST /api/news/refresh. */
export interface NewsRefreshRequest {
  /** Optional source identifier to refresh only one configured source. */
  source_id?: string | null
}

/** Per-source refresh outcome returned by POST /api/news/refresh. */
export interface NewsRefreshSourceStatus {
  /** News source identifier (UUID). */
  id: string
  /** Human-readable news source name. */
  name: string
  /** Refresh outcome for the source. */
  status: NewsSourceStatus
  /** ISO-8601 UTC timestamp of the last refresh attempt. */
  last_fetched_at?: string | null
  /** ISO-8601 UTC timestamp of the last successful fetch and parse. */
  last_success_at?: string | null
  /** User-safe error summary from the last failed refresh. */
  last_error?: string | null
}

/** Result returned by POST /api/news/refresh. */
export interface NewsRefreshResponse {
  /** Number of sources that were refreshed. */
  refreshed_sources: number
  /** Number of newly stored news items. */
  new_items: number
  /** Total number of cached news items after refresh. */
  items_total: number
  /** Per-source statuses for the refresh attempt. */
  sources: NewsRefreshSourceStatus[]
}

/** Configured RSS/Atom news source returned by the news source API. */
export interface NewsSource {
  /** News source identifier (UUID). */
  id: string
  /** Character the source belongs to. */
  character_id: string
  /** Human-readable source name. */
  name: string
  /** RSS/Atom feed URL. */
  feed_url: string
  /** Location scope of the source: city or country. */
  scope: NewsScope
  /** Whether the source is active for refresh. */
  enabled: boolean
  /** ISO-8601 UTC timestamp of the last refresh attempt. */
  last_fetched_at?: string | null
  /** ISO-8601 UTC timestamp of the last successful fetch and parse. */
  last_success_at?: string | null
  /** User-safe error summary from the last failed refresh. */
  last_error?: string | null
}

/** Wrapper returned by GET /api/news/sources. */
export interface NewsSourceListResponse {
  items: NewsSource[]
}

/** Request body for POST /api/news/sources. */
export interface NewsSourceCreateRequest {
  /** Human-readable source name. */
  name: string
  /** RSS/Atom feed URL (http or https). */
  feed_url: string
  /** Location scope of the source: city or country. */
  scope: NewsScope
  /** Whether the source is active for refresh. Defaults to true on backend. */
  enabled?: boolean
}

/** Request body for PATCH /api/news/sources/{source_id}. */
export interface NewsSourceUpdateRequest {
  /** Updated human-readable source name. */
  name?: string
  /** Updated RSS/Atom feed URL (http or https). */
  feed_url?: string
  /** Updated location scope: city or country. */
  scope?: NewsScope
  /** Updated enabled flag. */
  enabled?: boolean
}
