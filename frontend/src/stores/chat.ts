import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { Message } from '@/types/chat'

/**
 * Chat timeline store skeleton.
 *
 * Holds shared chat state for the timeline UI. Full send/stream/retry/feedback
 * behavior is added by user-story phases; this skeleton keeps the shape stable.
 */
export const useChatStore = defineStore('chat', () => {
  const messages = ref<Message[]>([])
  const isLoading = ref(false)
  const isTyping = ref(false)
  const isSending = ref(false)
  const isStreaming = ref(false)
  const error = ref<string | null>(null)

  const isEmpty = computed(() => !isLoading.value && messages.value.length === 0)
  const isBusy = computed(
    () => isLoading.value || isSending.value || isTyping.value || isStreaming.value,
  )

  function clearError(): void {
    error.value = null
  }

  function reset(): void {
    messages.value = []
    isLoading.value = false
    isTyping.value = false
    isSending.value = false
    isStreaming.value = false
    error.value = null
  }

  return {
    messages,
    isLoading,
    isTyping,
    isSending,
    isStreaming,
    error,
    isEmpty,
    isBusy,
    clearError,
    reset,
  }
})
