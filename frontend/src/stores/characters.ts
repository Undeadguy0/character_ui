import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { listCharacters } from '@/api/characters'
import { listConversations } from '@/api/conversations'
import { getSafeErrorMessage } from '@/api/client'
import type { Character } from '@/types/character'
import type { Conversation } from '@/types/conversation'

/**
 * Characters/conversations store skeleton.
 * Holds selected character/chat state for feature 008 UI flows.
 */
export const useCharactersStore = defineStore('characters', () => {
  const characters = ref<Character[]>([])
  const conversations = ref<Conversation[]>([])
  const selectedCharacterId = ref<string | null>(null)
  const selectedConversationId = ref<string | null>(null)
  const isLoadingCharacters = ref(false)
  const isLoadingConversations = ref(false)
  const error = ref<string | null>(null)

  const selectedCharacter = computed<Character | null>(
    () => characters.value.find((character) => character.id === selectedCharacterId.value) ?? null,
  )

  const selectedConversation = computed<Conversation | null>(
    () =>
      conversations.value.find(
        (conversation) => conversation.id === selectedConversationId.value,
      ) ?? null,
  )

  const hasCharacters = computed(() => characters.value.length > 0)

  function clearError(): void {
    error.value = null
  }

  function selectCharacter(characterId: string | null): void {
    selectedCharacterId.value = characterId
    selectedConversationId.value = null
    conversations.value = []
  }

  function selectConversation(conversationId: string | null): void {
    selectedConversationId.value = conversationId
  }

  async function loadCharacters(): Promise<void> {
    isLoadingCharacters.value = true
    error.value = null
    try {
      const response = await listCharacters()
      characters.value = response.items
      if (
        selectedCharacterId.value &&
        !characters.value.some((character) => character.id === selectedCharacterId.value)
      ) {
        selectedCharacterId.value = null
        selectedConversationId.value = null
        conversations.value = []
      }
    } catch (err) {
      error.value = getSafeErrorMessage(err)
    } finally {
      isLoadingCharacters.value = false
    }
  }

  async function loadConversations(characterId: string): Promise<void> {
    isLoadingConversations.value = true
    error.value = null
    try {
      const response = await listConversations(characterId)
      // Ignore stale responses when selection changed during request.
      if (selectedCharacterId.value !== characterId) return
      conversations.value = response.items
      if (
        selectedConversationId.value &&
        !conversations.value.some(
          (conversation) => conversation.id === selectedConversationId.value,
        )
      ) {
        selectedConversationId.value = null
      }
    } catch (err) {
      if (selectedCharacterId.value === characterId) {
        error.value = getSafeErrorMessage(err)
      }
    } finally {
      if (selectedCharacterId.value === characterId) {
        isLoadingConversations.value = false
      }
    }
  }

  function reset(): void {
    characters.value = []
    conversations.value = []
    selectedCharacterId.value = null
    selectedConversationId.value = null
    isLoadingCharacters.value = false
    isLoadingConversations.value = false
    error.value = null
  }

  return {
    characters,
    conversations,
    selectedCharacterId,
    selectedConversationId,
    selectedCharacter,
    selectedConversation,
    hasCharacters,
    isLoadingCharacters,
    isLoadingConversations,
    error,
    clearError,
    selectCharacter,
    selectConversation,
    loadCharacters,
    loadConversations,
    reset,
  }
})
