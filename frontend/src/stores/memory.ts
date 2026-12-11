import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { getSafeErrorMessage } from '@/api/client'
import { deleteMemoryFact, listMemoryFacts } from '@/api/memory'
import type { MemoryFact } from '@/types/memory'

const DEFAULT_LIST_ERROR = 'Не удалось загрузить память. Попробуйте ещё раз.'
const DEFAULT_DELETE_ERROR = 'Не удалось удалить факт. Попробуйте ещё раз.'
const NO_CHARACTER_ERROR = 'Персонаж не выбран.'

/**
 * Memory facts store.
 *
 * Holds memory tab state for the selected character and actions: list facts
 * and delete a fact with optimistic removal and rollback on error.
 */
export const useMemoryStore = defineStore('memory', () => {
  const characterId = ref<string | null>(null)
  const facts = ref<MemoryFact[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  const isEmpty = computed(() => !isLoading.value && facts.value.length === 0)

  function clearError(): void {
    error.value = null
  }

  /**
   * Sets the active character context for memory data.
   * Clears previously loaded character-specific state when the character changes.
   */
  function setCharacterId(id: string | null): void {
    if (characterId.value === id) return
    characterId.value = id
    facts.value = []
    isLoading.value = false
    error.value = null
  }

  /**
   * Loads active memory facts from GET /api/characters/{character_id}/memory/facts.
   * Replaces the current list on success.
   * No-op when no character is selected.
   */
  async function loadFacts(limit?: number): Promise<MemoryFact[]> {
    const currentCharacterId = characterId.value
    if (!currentCharacterId) {
      facts.value = []
      return facts.value
    }

    error.value = null
    isLoading.value = true
    try {
      const response = await listMemoryFacts(currentCharacterId, limit)
      if (characterId.value !== currentCharacterId) return facts.value
      facts.value = response.items.slice()
      return facts.value
    } catch (err) {
      if (characterId.value === currentCharacterId) {
        error.value = getSafeErrorMessage(err, DEFAULT_LIST_ERROR)
      }
      throw err
    } finally {
      if (characterId.value === currentCharacterId) {
        isLoading.value = false
      }
    }
  }

  /**
   * Deletes a memory fact by id with optimistic removal.
   * On failure, restores the removed fact to its original position and throws.
   */
  async function deleteFact(factId: string): Promise<void> {
    const currentCharacterId = characterId.value
    if (!currentCharacterId) {
      error.value = NO_CHARACTER_ERROR
      throw new Error(NO_CHARACTER_ERROR)
    }

    const index = facts.value.findIndex((fact) => fact.id === factId)
    if (index === -1) return

    error.value = null
    const [removed] = facts.value.splice(index, 1)
    if (!removed) return

    try {
      await deleteMemoryFact(currentCharacterId, factId)
    } catch (err) {
      // Roll back optimistic removal at the original position.
      if (characterId.value === currentCharacterId) {
        const insertAt = Math.min(index, facts.value.length)
        facts.value.splice(insertAt, 0, removed)
        error.value = getSafeErrorMessage(err, DEFAULT_DELETE_ERROR)
      }
      throw err
    }
  }

  function reset(): void {
    characterId.value = null
    facts.value = []
    isLoading.value = false
    error.value = null
  }

  return {
    characterId,
    facts,
    isLoading,
    error,
    isEmpty,
    setCharacterId,
    clearError,
    loadFacts,
    deleteFact,
    reset,
  }
})
