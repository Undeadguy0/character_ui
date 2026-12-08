<script setup lang="ts">
import { computed } from 'vue'

import MessageBubble from '@/components/chat/MessageBubble.vue'
import TypingIndicator from '@/components/chat/TypingIndicator.vue'
import type { Message } from '@/types/chat'

const props = withDefaults(
  defineProps<{
    /** Chronological conversation messages. */
    messages: Message[]
    /** When true, show typing indicator (reply pending/streaming). */
    isTyping?: boolean
    /** Display name for character bubbles and typing label. */
    characterName?: string
  }>(),
  {
    isTyping: false,
    characterName: 'Мира',
  },
)

const showTyping = computed(() => {
  if (props.isTyping) {
    return true
  }
  return props.messages.some(
    (message) =>
      message.role === 'character' &&
      message.status === 'pending' &&
      message.content.trim().length === 0,
  )
})

/** Prefer TypingIndicator over empty pending character bubbles. */
const visibleMessages = computed(() => {
  if (!showTyping.value) {
    return props.messages
  }
  return props.messages.filter(
    (message) =>
      !(
        message.role === 'character' &&
        message.status === 'pending' &&
        message.content.trim().length === 0
      ),
  )
})
</script>

<template>
  <div
    class="message-list"
    role="log"
    aria-live="polite"
    aria-relevant="additions"
    :aria-label="`Переписка с ${characterName}`"
  >
    <MessageBubble
      v-for="message in visibleMessages"
      :key="message.id"
      :message="message"
      :character-name="characterName"
    />
    <TypingIndicator v-if="showTyping" :character-name="characterName" />
  </div>
</template>

<style scoped>
.message-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  gap: var(--space-message-gap);
  padding: var(--space-md) var(--space-chat-gutter) var(--space-sm);
  background: var(--color-surface);
}
</style>
