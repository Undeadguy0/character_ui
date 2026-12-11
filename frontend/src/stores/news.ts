import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { getSafeErrorMessage } from '@/api/client'
import {
  createNewsSource,
  deleteNewsSource,
  listNews,
  listNewsSources,
  refreshNews,
  updateNewsSource,
} from '@/api/news'
import type {
  NewsItem,
  NewsRefreshRequest,
  NewsRefreshResponse,
  NewsSource,
  NewsSourceCreateRequest,
  NewsSourceUpdateRequest,
} from '@/types/news'

const DEFAULT_ITEMS_ERROR = 'Не удалось загрузить новости. Попробуйте ещё раз.'
const DEFAULT_SOURCES_ERROR = 'Не удалось загрузить источники новостей. Попробуйте ещё раз.'
const DEFAULT_REFRESH_ERROR = 'Не удалось обновить новости. Попробуйте ещё раз.'
const DEFAULT_CREATE_SOURCE_ERROR = 'Не удалось добавить источник новостей. Попробуйте ещё раз.'
const DEFAULT_UPDATE_SOURCE_ERROR = 'Не удалось сохранить источник новостей. Попробуйте ещё раз.'
const DEFAULT_DELETE_SOURCE_ERROR = 'Не удалось удалить источник новостей. Попробуйте ещё раз.'

function toNewsError(err: unknown, fallback: string): string {
  return getSafeErrorMessage(err, fallback)
}

/**
 * News store.
 *
 * Holds real news items and configured RSS sources. Provides actions for
 * listing items/sources, refreshing feeds, and source CRUD so the News and
 * Settings tabs can reuse the same state and error handling.
 */
export const useNewsStore = defineStore('news', () => {
  const items = ref<NewsItem[]>([])
  const sources = ref<NewsSource[]>([])
  const isLoading = ref(false)
  const isRefreshing = ref(false)
  const error = ref<string | null>(null)

  const isEmpty = computed(() => !isLoading.value && items.value.length === 0)
  const hasSources = computed(() => sources.value.length > 0)

  function clearError(): void {
    error.value = null
  }

  function reset(): void {
    items.value = []
    sources.value = []
    isLoading.value = false
    isRefreshing.value = false
    error.value = null
  }

  /**
   * Loads cached real news items from GET /api/news.
   * Preserves sources state; replaces items on success.
   */
  async function loadItems(limit?: number): Promise<NewsItem[]> {
    error.value = null
    isLoading.value = true
    try {
      const response = await listNews(limit)
      items.value = response.items.slice()
      return items.value
    } catch (err) {
      error.value = toNewsError(err, DEFAULT_ITEMS_ERROR)
      throw err
    } finally {
      isLoading.value = false
    }
  }

  /**
   * Loads configured news sources from GET /api/news/sources.
   * Preserves items state; replaces sources on success.
   */
  async function loadSources(): Promise<NewsSource[]> {
    error.value = null
    isLoading.value = true
    try {
      const response = await listNewsSources()
      sources.value = response.items.slice()
      return sources.value
    } catch (err) {
      error.value = toNewsError(err, DEFAULT_SOURCES_ERROR)
      throw err
    } finally {
      isLoading.value = false
    }
  }

  /**
   * Loads both sources and items. Useful for initial tab rendering.
   * Keeps any successfully loaded data on partial failure.
   */
  async function loadAll(limit?: number): Promise<void> {
    error.value = null
    isLoading.value = true
    try {
      const [sourcesResult, itemsResult] = await Promise.allSettled([
        listNewsSources(),
        listNews(limit),
      ])

      if (sourcesResult.status === 'fulfilled') {
        sources.value = sourcesResult.value.items.slice()
      }
      if (itemsResult.status === 'fulfilled') {
        items.value = itemsResult.value.items.slice()
      }

      if (sourcesResult.status === 'rejected' || itemsResult.status === 'rejected') {
        const firstError =
          itemsResult.status === 'rejected'
            ? itemsResult.reason
            : (sourcesResult as PromiseRejectedResult).reason
        error.value = toNewsError(
          firstError,
          itemsResult.status === 'rejected' ? DEFAULT_ITEMS_ERROR : DEFAULT_SOURCES_ERROR,
        )
        throw firstError instanceof Error ? firstError : new Error(String(firstError))
      }
    } finally {
      isLoading.value = false
    }
  }

  /**
   * Refreshes news from POST /api/news/refresh (all sources or one source).
   * On success reloads items and sources so the UI reflects refreshed cache/status.
   */
  async function refresh(
    sourceId?: string | null,
    limit?: number,
  ): Promise<NewsRefreshResponse> {
    error.value = null
    isRefreshing.value = true
    try {
      const request: NewsRefreshRequest = {}
      if (sourceId) {
        request.source_id = sourceId
      }
      const response = await refreshNews(request)

      // Reload lists so item cache and per-source statuses are current.
      const [sourcesResult, itemsResult] = await Promise.allSettled([
        listNewsSources(),
        listNews(limit),
      ])

      if (sourcesResult.status === 'fulfilled') {
        sources.value = sourcesResult.value.items.slice()
      }
      if (itemsResult.status === 'fulfilled') {
        items.value = itemsResult.value.items.slice()
      }

      // Refresh itself succeeded; surface reload failure only if it happened.
      if (sourcesResult.status === 'rejected' || itemsResult.status === 'rejected') {
        const reloadError =
          itemsResult.status === 'rejected'
            ? itemsResult.reason
            : (sourcesResult as PromiseRejectedResult).reason
        error.value = toNewsError(
          reloadError,
          itemsResult.status === 'rejected' ? DEFAULT_ITEMS_ERROR : DEFAULT_SOURCES_ERROR,
        )
      }

      return response
    } catch (err) {
      error.value = toNewsError(err, DEFAULT_REFRESH_ERROR)
      throw err
    } finally {
      isRefreshing.value = false
    }
  }

  /**
   * Creates a news source (POST /api/news/sources). Reusable from Settings tab.
   * Appends the created source to local state on success.
   */
  async function createSource(request: NewsSourceCreateRequest): Promise<NewsSource> {
    error.value = null
    try {
      const created = await createNewsSource(request)
      sources.value = [...sources.value, created]
      return created
    } catch (err) {
      error.value = toNewsError(err, DEFAULT_CREATE_SOURCE_ERROR)
      throw err
    }
  }

  /**
   * Updates a news source (PATCH /api/news/sources/{id}). Reusable from Settings tab.
   * Replaces the source in local state on success.
   */
  async function updateSource(
    sourceId: string,
    request: NewsSourceUpdateRequest,
  ): Promise<NewsSource> {
    error.value = null
    try {
      const updated = await updateNewsSource(sourceId, request)
      const idx = sources.value.findIndex((source) => source.id === sourceId)
      if (idx === -1) {
        sources.value = [...sources.value, updated]
      } else {
        const next = sources.value.slice()
        next[idx] = updated
        sources.value = next
      }
      return updated
    } catch (err) {
      error.value = toNewsError(err, DEFAULT_UPDATE_SOURCE_ERROR)
      throw err
    }
  }

  /**
   * Deletes a news source (DELETE /api/news/sources/{id}). Reusable from Settings tab.
   * Removes the source and its cached items from local state on success.
   */
  async function removeSource(sourceId: string): Promise<void> {
    error.value = null
    try {
      await deleteNewsSource(sourceId)
      sources.value = sources.value.filter((source) => source.id !== sourceId)
      items.value = items.value.filter((item) => item.source_id !== sourceId)
    } catch (err) {
      error.value = toNewsError(err, DEFAULT_DELETE_SOURCE_ERROR)
      throw err
    }
  }

  return {
    items,
    sources,
    isLoading,
    isRefreshing,
    error,
    isEmpty,
    hasSources,
    clearError,
    reset,
    loadItems,
    loadSources,
    loadAll,
    refresh,
    createSource,
    updateSource,
    removeSource,
  }
})
