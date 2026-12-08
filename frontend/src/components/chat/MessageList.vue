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

/** First-run empty conversation: no messages and nothing in flight. */
const isEmpty = computed(
  () => props.messages.length === 0 && !showTyping.value,
)

const emptyHint = computed(
  () =>
    `Напиши ${props.characterName} — она ответит и запомнит, что важно.`,
)
</script>

<template>
  <div
    class="message-list"
    :class="{ 'message-list--empty': isEmpty }"
    role="log"
    aria-live="polite"
    aria-relevant="additions"
    :aria-label="`Переписка с ${characterName}`"
  >
    <div
      v-if="isEmpty"
      class="message-list__empty"
      role="status"
      aria-live="polite"
    >
      <span class="message-list__empty-icon" aria-hidden="true">
        <svg
          width="24"
          height="24"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path
            d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"
          />
          <path d="M14 2v6h6" />
          <path d="M8 13h8" />
          <path d="M8 17h5" />
        </svg>
      </span>
      <p class="message-list__empty-title">Пока тихо</p>
      <p class="message-list__empty-body">{{ emptyHint }}</p>
    </div>

    <template v-else>
      <MessageBubble
        v-for="message in visibleMessages"
        :key="message.id"
        :message="message"
        :character-name="characterName"
      />
      <TypingIndicator v-if="showTyping" :character-name="characterName" />
    </template>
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

.message-list--empty {
  justify-content: center;
  align-items: center;
}

.message-list__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-sm);
  max-width: 280px;
  padding: var(--space-xxl) var(--space-md);
  text-align: center;
}

.message-list__empty-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  margin-bottom: var(--space-xs);
  border-radius: var(--radius-full);
  background: var(--color-surface2);
  color: var(--color-on-surface-variant);
}

.message-list__empty-title {
  margin: 0;
  font: 600 16px/24px var(--font-sans);
  letter-spacing: 0;
  color: var(--color-on-surface);
}

.message-list__empty-body {
  margin: 0;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}
</style>
