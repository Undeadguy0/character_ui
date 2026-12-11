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
const NO_CHARACTER_ERROR = 'Персонаж не выбран.'

function toNewsError(err: unknown, fallback: string): string {
  return getSafeErrorMessage(err, fallback)
}

function requireCharacterId(characterId: string | null): string {
  if (!characterId) {
    throw new Error(NO_CHARACTER_ERROR)
  }
  return characterId
}

/**
 * News store.
 *
 * Holds real news items and configured RSS sources for the selected character.
 * Provides actions for listing items/sources, refreshing feeds, and source CRUD
 * so the News and Settings tabs can reuse the same state and error handling.
 */
export const useNewsStore = defineStore('news', () => {
  const characterId = ref<string | null>(null)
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

  /**
   * Sets the active character context for news data.
   * Clears previously loaded character-specific state when the character changes.
   */
  function setCharacterId(id: string | null): void {
    if (characterId.value === id) return
    characterId.value = id
    items.value = []
    sources.value = []
    isLoading.value = false
    isRefreshing.value = false
    error.value = null
  }

  function reset(): void {
    characterId.value = null
    items.value = []
    sources.value = []
    isLoading.value = false
    isRefreshing.value = false
    error.value = null
  }

  /**
   * Loads cached real news items from GET /api/characters/{character_id}/news.
   * Preserves sources state; replaces items on success.
   * No-op when no character is selected.
   */
  async function loadItems(limit?: number): Promise<NewsItem[]> {
    const currentCharacterId = characterId.value
    if (!currentCharacterId) {
      items.value = []
      return items.value
    }

    error.value = null
    isLoading.value = true
    try {
      const response = await listNews(currentCharacterId, limit)
      if (characterId.value !== currentCharacterId) return items.value
      items.value = response.items.slice()
      return items.value
    } catch (err) {
      if (characterId.value === currentCharacterId) {
        error.value = toNewsError(err, DEFAULT_ITEMS_ERROR)
      }
      throw err
    } finally {
      if (characterId.value === currentCharacterId) {
        isLoading.value = false
      }
    }
  }

  /**
   * Loads configured news sources from GET /api/characters/{character_id}/news/sources.
   * Preserves items state; replaces sources on success.
   * No-op when no character is selected.
   */
  async function loadSources(): Promise<NewsSource[]> {
    const currentCharacterId = characterId.value
    if (!currentCharacterId) {
      sources.value = []
      return sources.value
    }

    error.value = null
    isLoading.value = true
    try {
      const response = await listNewsSources(currentCharacterId)
      if (characterId.value !== currentCharacterId) return sources.value
      sources.value = response.items.slice()
      return sources.value
    } catch (err) {
      if (characterId.value === currentCharacterId) {
        error.value = toNewsError(err, DEFAULT_SOURCES_ERROR)
      }
      throw err
    } finally {
      if (characterId.value === currentCharacterId) {
        isLoading.value = false
      }
    }
  }

  /**
   * Loads both sources and items. Useful for initial tab rendering.
   * Keeps any successfully loaded data on partial failure.
   * No-op when no character is selected.
   */
  async function loadAll(limit?: number): Promise<void> {
    const currentCharacterId = characterId.value
    if (!currentCharacterId) {
      items.value = []
      sources.value = []
      error.value = null
      return
    }

    error.value = null
    isLoading.value = true
    try {
      const [sourcesResult, itemsResult] = await Promise.allSettled([
        listNewsSources(currentCharacterId),
        listNews(currentCharacterId, limit),
      ])

      if (characterId.value !== currentCharacterId) return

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
      if (characterId.value === currentCharacterId) {
        isLoading.value = false
      }
    }
  }

  /**
   * Refreshes news from POST /api/characters/{character_id}/news/refresh
   * (all sources or one source when source_id is provided).
   * On success reloads items and sources so the UI reflects refreshed cache/status.
   */
  async function refresh(
    sourceId?: string | null,
    limit?: number,
  ): Promise<NewsRefreshResponse> {
    const currentCharacterId = requireCharacterId(characterId.value)

    error.value = null
    isRefreshing.value = true
    try {
      const request: NewsRefreshRequest = {}
      if (sourceId) {
        request.source_id = sourceId
      }
      const response = await refreshNews(currentCharacterId, request)
      if (characterId.value !== currentCharacterId) return response

      // Reload lists so item cache and per-source statuses are current.
      const [sourcesResult, itemsResult] = await Promise.allSettled([
        listNewsSources(currentCharacterId),
        listNews(currentCharacterId, limit),
      ])

      if (characterId.value !== currentCharacterId) return response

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
      if (characterId.value === currentCharacterId) {
        error.value = toNewsError(err, DEFAULT_REFRESH_ERROR)
      }
      throw err
    } finally {
      if (characterId.value === currentCharacterId) {
        isRefreshing.value = false
      }
    }
  }

  /**
   * Creates a news source (POST /api/characters/{character_id}/news/sources).
   * Appends the created source to local state on success.
   */
  async function createSource(request: NewsSourceCreateRequest): Promise<NewsSource> {
    const currentCharacterId = requireCharacterId(characterId.value)

    error.value = null
    try {
      const created = await createNewsSource(currentCharacterId, request)
      if (characterId.value === currentCharacterId) {
        sources.value = [...sources.value, created]
      }
      return created
    } catch (err) {
      if (characterId.value === currentCharacterId) {
        error.value = toNewsError(err, DEFAULT_CREATE_SOURCE_ERROR)
      }
      throw err
    }
  }

  /**
   * Updates a news source (PATCH /api/characters/{character_id}/news/sources/{id}).
   * Replaces the source in local state on success.
   */
  async function updateSource(
    sourceId: string,
    request: NewsSourceUpdateRequest,
  ): Promise<NewsSource> {
    const currentCharacterId = requireCharacterId(characterId.value)

    error.value = null
    try {
      const updated = await updateNewsSource(currentCharacterId, sourceId, request)
      if (characterId.value === currentCharacterId) {
        const idx = sources.value.findIndex((source) => source.id === sourceId)
        if (idx === -1) {
          sources.value = [...sources.value, updated]
        } else {
          const next = sources.value.slice()
          next[idx] = updated
          sources.value = next
        }
      }
      return updated
    } catch (err) {
      if (characterId.value === currentCharacterId) {
        error.value = toNewsError(err, DEFAULT_UPDATE_SOURCE_ERROR)
      }
      throw err
    }
  }

  /**
   * Deletes a news source (DELETE /api/characters/{character_id}/news/sources/{id}).
   * Removes the source and its cached items from local state on success.
   */
  async function removeSource(sourceId: string): Promise<void> {
    const currentCharacterId = requireCharacterId(characterId.value)

    error.value = null
    try {
      await deleteNewsSource(currentCharacterId, sourceId)
      if (characterId.value === currentCharacterId) {
        sources.value = sources.value.filter((source) => source.id !== sourceId)
        items.value = items.value.filter((item) => item.source_id !== sourceId)
      }
    } catch (err) {
      if (characterId.value === currentCharacterId) {
        error.value = toNewsError(err, DEFAULT_DELETE_SOURCE_ERROR)
      }
      throw err
    }
  }

  return {
    characterId,
    items,
    sources,
    isLoading,
    isRefreshing,
    error,
    isEmpty,
    hasSources,
    setCharacterId,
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
