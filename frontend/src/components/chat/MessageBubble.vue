<script setup lang="ts">
import { computed } from 'vue'

import type { Message } from '@/types/chat'

/** UI presentation for a bubble; failed never surfaces partial text as content. */
export type MessagePresentation = 'content' | 'pending' | 'error' | 'hidden-partial'

const props = withDefaults(
  defineProps<{
    message: Message
    /** Display name for character messages. */
    characterName?: string
  }>(),
  {
    characterName: 'Мира',
  },
)

const isUser = computed(() => props.message.role === 'user')

const isFailed = computed(() => props.message.status === 'failed')

const hasPartialContent = computed(() => props.message.content.trim().length > 0)

/**
 * Presentation state:
 * - content: show message text (completed / streaming pending)
 * - pending: empty in-flight placeholder
 * - error: failed with no leftover text
 * - hidden-partial: failed with leftover partial text that must stay hidden
 */
const presentation = computed<MessagePresentation>(() => {
  if (props.message.status === 'failed') {
    return hasPartialContent.value ? 'hidden-partial' : 'error'
  }
  if (hasPartialContent.value) {
    return 'content'
  }
  if (props.message.status === 'pending') {
    return 'pending'
  }
  return 'content'
})

const showSuccessfulContent = computed(() => presentation.value === 'content')

const showPendingPlaceholder = computed(() => presentation.value === 'pending')

const showErrorPresentation = computed(
  () => presentation.value === 'error' || presentation.value === 'hidden-partial',
)

const errorText = computed(
  () => props.message.error?.message ?? 'Не удалось получить ответ',
)

const timeLabel = computed(() => formatMessageTime(props.message.created_at))

const ariaLabel = computed(() => {
  const who = isUser.value ? 'Вы' : props.characterName
  if (isFailed.value) {
    return `Сообщение ${who}, ошибка: ${errorText.value}`
  }
  return `Сообщение ${who}, ${timeLabel.value}`
})

const statusLabel = computed(() => {
  switch (props.message.status) {
    case 'pending':
      return 'отправляется'
    case 'failed':
      return props.message.error?.message ?? 'Ошибка'
    default:
      return null
  }
})

function formatMessageTime(iso: string): string {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  return date.toLocaleTimeString('ru-RU', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}
</script>

<template>
  <article
    class="message-bubble"
    :class="[
      isUser ? 'message-bubble--user' : 'message-bubble--character',
      `message-bubble--${message.status}`,
      showErrorPresentation ? 'message-bubble--error-presentation' : null,
    ]"
    :data-presentation="presentation"
    :aria-label="ariaLabel"
    :aria-invalid="isFailed ? true : undefined"
  >
    <div class="message-bubble__main">
      <div v-if="!isUser" class="message-bubble__meta">
        <b class="message-bubble__name">{{ characterName }}</b>
        <time v-if="timeLabel" class="message-bubble__time" :datetime="message.created_at">
          {{ timeLabel }}
        </time>
      </div>

      <div class="message-bubble__body type-message-body">
        <p
          v-if="showSuccessfulContent"
          class="message-bubble__content"
        >
          {{ message.content }}
        </p>
        <p
          v-else-if="showPendingPlaceholder"
          class="message-bubble__content message-bubble__content--empty"
        >
          …
        </p>
        <p
          v-else-if="showErrorPresentation"
          class="message-bubble__content message-bubble__content--failed"
          role="alert"
        >
          {{ errorText }}
        </p>
      </div>

      <div class="message-bubble__footer">
        <time
          v-if="isUser && timeLabel"
          class="message-bubble__time"
          :datetime="message.created_at"
        >
          {{ timeLabel }}
        </time>
        <span
          v-if="statusLabel"
          class="message-bubble__status"
          :data-status="message.status"
        >
          {{ statusLabel }}
        </span>
      </div>
    </div>
  </article>
</template>

<style scoped>
.message-bubble {
  display: flex;
  max-width: 94%;
}

.message-bubble--user {
  margin-left: auto;
  justify-content: flex-end;
  max-width: 76%;
}

.message-bubble--character {
  margin-right: auto;
}

.message-bubble__main {
  min-width: 0;
  padding: var(--space-md);
  border-radius: var(--radius-md);
}

.message-bubble--user .message-bubble__main {
  background: var(--color-user-bubble);
  border: 1px solid var(--color-user-bubble-border);
  border-radius: 14px 14px 4px 14px;
  color: var(--color-on-surface);
}

.message-bubble--character .message-bubble__main {
  background: var(--color-surface);
  border: 1px solid var(--color-outline-variant);
  border-radius: 14px 14px 14px 4px;
  color: var(--color-on-surface);
}

.message-bubble__meta {
  display: flex;
  align-items: baseline;
  gap: var(--space-sm);
  margin-bottom: var(--space-xs);
}

.message-bubble__name {
  font: 600 13px/20px var(--font-heading);
  letter-spacing: 0;
}

.message-bubble__body {
  overflow-wrap: anywhere;
}

.message-bubble__content {
  margin: 0;
  white-space: pre-wrap;
}

.message-bubble__content--empty {
  color: var(--color-on-surface-variant);
}

.message-bubble__content--failed {
  color: var(--color-error);
}

.message-bubble__footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-sm);
  margin-top: var(--space-xs);
}

.message-bubble__time {
  font: 500 10px/14px var(--font-mono);
  letter-spacing: 0.4px;
  color: var(--color-on-surface-variant);
}

.message-bubble__meta .message-bubble__time {
  margin: 0;
}

.message-bubble__status {
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 0.2px;
  color: var(--color-on-surface-variant);
}

.message-bubble__status[data-status='pending'] {
  color: var(--color-typing);
}

.message-bubble__status[data-status='failed'] {
  color: var(--color-error);
}

.message-bubble--failed.message-bubble--character .message-bubble__main,
.message-bubble--error-presentation.message-bubble--character .message-bubble__main {
  background: var(--color-error-container);
  border-color: var(--color-error);
}
</style>
