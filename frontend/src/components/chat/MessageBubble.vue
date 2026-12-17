<script setup lang="ts">
import { computed } from 'vue'

import type { Message } from '@/types/chat'

/** UI presentation for a bubble; failed never surfaces partial text as content. */
export type MessagePresentation = 'content' | 'pending' | 'error' | 'hidden-partial'

/**
 * Message shape accepted by the bubble.
 * Extends the base chat Message with optional timeline fields so the component
 * stays compatible as the chat timeline gains news/story metadata.
 */
export type BubbleMessage = Message & {
  type?: 'message' | 'news_card'
  title?: string | null
  summary?: string | null
  source_name?: string | null
  original_url?: string | null
  is_fiction?: boolean | null
}

const props = withDefaults(
  defineProps<{
    message: BubbleMessage
    /** Display name for character messages. */
    characterName?: string
  }>(),
  {
    characterName: 'Персонаж',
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

const authorLabel = computed(() => (isUser.value ? 'Вы' : props.characterName))

const statusText = computed(() => {
  switch (props.message.status) {
    case 'pending':
      return 'Отправляется…'
    case 'failed':
      return props.message.error?.message ?? 'Ошибка отправки'
    default:
      return null
  }
})

const statusHint = computed(() => {
  switch (props.message.status) {
    case 'pending':
      return 'Сообщение отправляется'
    case 'failed':
      return props.message.error?.message ?? 'Не удалось получить ответ'
    case 'completed':
      return 'Доставлено'
    default:
      return 'Статус неизвестен'
  }
})

const ariaLabel = computed(() => {
  const parts = [`Сообщение ${authorLabel.value}`]
  if (timeLabel.value) {
    parts.push(`время ${timeLabel.value}`)
  }
  if (isFailed.value) {
    parts.push(`ошибка: ${errorText.value}`)
  } else if (props.message.status === 'pending') {
    parts.push('отправляется')
  }
  return parts.join(', ')
})

type FeedbackValue = 'up' | 'down'
type FeedbackLike =
  | FeedbackValue
  | {
      selected?: FeedbackValue | null
      value?: FeedbackValue | null
      pending?: boolean
    }
  | null
  | undefined

const feedbackSelected = computed<FeedbackValue | null>(() => {
  const raw = (props.message as BubbleMessage & { feedback?: FeedbackLike }).feedback
  if (raw === 'up' || raw === 'down') return raw
  if (raw && typeof raw === 'object') {
    const selected = raw.selected ?? raw.value ?? null
    if (selected === 'up' || selected === 'down') return selected
  }
  return null
})

const showFeedback = computed(
  () =>
    !isUser.value &&
    props.message.status === 'completed' &&
    props.message.content.trim().length > 0,
)

const feedbackPending = computed(() => {
  const raw = (props.message as BubbleMessage & { feedback?: FeedbackLike }).feedback
  return !!(raw && typeof raw === 'object' && raw.pending)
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
        <p class="message-bubble__author">
          <span class="message-bubble__role">Персонаж</span>
          <b class="message-bubble__name">{{ characterName }}</b>
        </p>
        <time
          v-if="timeLabel"
          class="message-bubble__time"
          :datetime="message.created_at"
        >
          <span class="sr-only">Время: </span>{{ timeLabel }}
        </time>
      </div>

      <div class="message-bubble__body type-message-body">
        <p v-if="showSuccessfulContent" class="message-bubble__content">
          {{ message.content }}
        </p>
        <p
          v-else-if="showPendingPlaceholder"
          class="message-bubble__content message-bubble__content--empty"
          aria-hidden="true"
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
        <p v-if="isUser" class="message-bubble__author message-bubble__author--user">
          <span class="message-bubble__role">Вы</span>
        </p>
        <time
          v-if="isUser && timeLabel"
          class="message-bubble__time"
          :datetime="message.created_at"
        >
          <span class="sr-only">Время: </span>{{ timeLabel }}
        </time>
        <span
          class="message-bubble__status"
          :data-status="message.status"
          :aria-label="`Статус: ${statusHint}`"
        >
          <span v-if="statusText">{{ statusText }}</span>
          <span v-else class="sr-only">{{ statusHint }}</span>
        </span>
      </div>

      <div
        v-if="showFeedback"
        class="message-bubble__feedback"
        aria-label="Оценка ответа"
      >
        <span class="message-bubble__feedback-label">Оценить:</span>
        <button
          type="button"
          class="message-bubble__feedback-btn"
          :class="{ 'message-bubble__feedback-btn--selected': feedbackSelected === 'up' }"
          :aria-pressed="feedbackSelected === 'up'"
          :data-selected="feedbackSelected === 'up' ? 'true' : 'false'"
          aria-label="Полезный ответ 👍"
          :disabled="feedbackPending"
        >
          <span aria-hidden="true">👍</span>
        </button>
        <button
          type="button"
          class="message-bubble__feedback-btn"
          :class="{ 'message-bubble__feedback-btn--selected': feedbackSelected === 'down' }"
          :aria-pressed="feedbackSelected === 'down'"
          :data-selected="feedbackSelected === 'down' ? 'true' : 'false'"
          aria-label="Неудачный ответ 👎"
          :disabled="feedbackPending"
        >
          <span aria-hidden="true">👎</span>
        </button>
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
  justify-content: space-between;
  gap: var(--space-sm);
  margin-bottom: var(--space-xs);
}

.message-bubble__author {
  display: inline-flex;
  align-items: baseline;
  gap: 6px;
  margin: 0;
  min-width: 0;
}

.message-bubble__author--user {
  margin-right: auto;
}

.message-bubble__role {
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 0.4px;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.message-bubble__name {
  font: 600 13px/20px var(--font-heading);
  letter-spacing: 0;
  color: var(--color-on-surface);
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
  white-space: nowrap;
}

.message-bubble__meta .message-bubble__time {
  margin: 0;
}

.message-bubble__status {
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 0.2px;
  color: var(--color-on-surface-variant);
  min-height: 14px;
}

.message-bubble__status[data-status='pending'] {
  color: var(--color-typing);
}

.message-bubble__status[data-status='failed'] {
  color: var(--color-error);
}

.message-bubble__status[data-status='completed'] {
  color: var(--color-on-surface-variant);
}

.message-bubble--failed.message-bubble--character .message-bubble__main,
.message-bubble--error-presentation.message-bubble--character .message-bubble__main {
  background: var(--color-error-container);
  border-color: var(--color-error);
}

.message-bubble__feedback {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: var(--space-sm);
  padding-top: var(--space-xs);
  border-top: 1px solid var(--color-divider);
}

.message-bubble__feedback-label {
  font: 500 11px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
  margin-right: 2px;
}

.message-bubble__feedback-btn {
  min-width: 32px;
  min-height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 4px 8px;
  border-radius: var(--radius-full);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface);
  color: var(--color-on-surface-variant);
  font: 400 14px/1 var(--font-sans);
  cursor: pointer;
}

.message-bubble__feedback-btn:hover:not(:disabled) {
  background: var(--color-surface2);
  border-color: var(--color-on-surface-variant);
}

.message-bubble__feedback-btn:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.message-bubble__feedback-btn:disabled {
  opacity: 0.38;
  cursor: not-allowed;
}

.message-bubble__feedback-btn--selected {
  border-color: transparent;
}

.message-bubble__feedback-btn--selected[aria-label*="Полезный"] {
  background: var(--color-feedback-up);
  color: var(--color-on-primary);
}

.message-bubble__feedback-btn--selected[aria-label*="Неудачный"] {
  background: var(--color-feedback-down);
  color: var(--color-on-primary);
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

@media (max-width: 720px) {
  .message-bubble__feedback-btn {
    min-width: 44px;
    min-height: 44px;
  }
}
</style>
