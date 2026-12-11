import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { getSafeErrorMessage } from '@/api/client'
import { deleteMemoryFact, listMemoryFacts } from '@/api/memory'
import type { MemoryFact } from '@/types/memory'

const DEFAULT_LIST_ERROR = 'Не удалось загрузить память. Попробуйте ещё раз.'
const DEFAULT_DELETE_ERROR = 'Не удалось удалить факт. Попробуйте ещё раз.'

/**
 * Memory facts store.
 *
 * Holds memory tab state and actions: list facts and delete a fact with
 * optimistic removal and rollback on error.
 */
export const useMemoryStore = defineStore('memory', () => {
  const facts = ref<MemoryFact[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  const isEmpty = computed(() => !isLoading.value && facts.value.length === 0)

  function clearError(): void {
    error.value = null
  }

  /**
   * Loads active memory facts from GET /api/memory.
   * Replaces the current list on success.
   */
  async function loadFacts(limit?: number): Promise<MemoryFact[]> {
    error.value = null
    isLoading.value = true
    try {
      const response = await listMemoryFacts(limit)
      facts.value = response.items.slice()
      return facts.value
    } catch (err) {
      error.value = getSafeErrorMessage(err, DEFAULT_LIST_ERROR)
      throw err
    } finally {
      isLoading.value = false
    }
  }

  /**
   * Deletes a memory fact by id with optimistic removal.
   * On failure, restores the removed fact to its original position and throws.
   */
  async function deleteFact(factId: string): Promise<void> {
    const index = facts.value.findIndex((fact) => fact.id === factId)
    if (index === -1) return

    error.value = null
    const [removed] = facts.value.splice(index, 1)
    if (!removed) return

    try {
      await deleteMemoryFact(factId)
    } catch (err) {
      // Roll back optimistic removal at the original position.
      const insertAt = Math.min(index, facts.value.length)
      facts.value.splice(insertAt, 0, removed)
      error.value = getSafeErrorMessage(err, DEFAULT_DELETE_ERROR)
      throw err
    }
  }

  function reset(): void {
    facts.value = []
    isLoading.value = false
    error.value = null
  }

  return {
    facts,
    isLoading,
    error,
    isEmpty,
    clearError,
    loadFacts,
    deleteFact,
    reset,
  }
})
