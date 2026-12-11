import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { NewsItem, NewsSource } from '@/types/news'

/**
 * News store skeleton.
 *
 * Holds real news items and configured RSS sources. Fetch/refresh/source CRUD
 * actions are added in later user stories.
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
  }
})
