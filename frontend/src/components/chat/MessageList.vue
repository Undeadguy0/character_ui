<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'

import MessageBubble from '@/components/chat/MessageBubble.vue'
import TypingIndicator from '@/components/chat/TypingIndicator.vue'
import type { Message } from '@/types/chat'

/**
 * Timeline message shape accepted by the list.
 * Supports normal chat messages plus news-card/story metadata from the chat API.
 */
type TimelineMessage = Message & {
  type?: 'message' | 'news_card'
  source_name?: string | null
  original_url?: string | null
  title?: string | null
  summary?: string | null
  is_fiction?: boolean | null
}

type TimelineKind = 'user' | 'character' | 'news_card' | 'story'

const props = withDefaults(
  defineProps<{
    /** Chronological conversation messages. */
    messages: TimelineMessage[]
    /** When true, show typing indicator (reply pending/streaming). */
    isTyping?: boolean
    /** Display name for character bubbles and typing label. */
    characterName?: string
  }>(),
  {
    isTyping: false,
    characterName: 'Персонаж',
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
      message.content.trim().length === 0 &&
      !isNewsCard(message) &&
      !isStory(message),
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
        message.content.trim().length === 0 &&
        !isNewsCard(message) &&
        !isStory(message)
      ),
  )
})

/** First-run empty conversation: no messages and nothing in flight. */
const isEmpty = computed(() => props.messages.length === 0 && !showTyping.value)

const emptyHint = computed(
  () => `Напишите первое сообщение — ${props.characterName} ответит и запомнит важное.`,
)

function isNewsCard(message: TimelineMessage): boolean {
  return message.type === 'news_card'
}

function isStory(message: TimelineMessage): boolean {
  return message.is_fiction === true && !isNewsCard(message)
}

function kindOf(message: TimelineMessage): TimelineKind {
  if (isNewsCard(message)) return 'news_card'
  if (isStory(message)) return 'story'
  return message.role === 'user' ? 'user' : 'character'
}

function itemLabel(message: TimelineMessage): string {
  const kind = kindOf(message)
  if (kind === 'news_card') return 'Новость'
  if (kind === 'story') return 'История персонажа'
  if (kind === 'user') return 'Вы'
  return props.characterName
}

function ariaLabelFor(message: TimelineMessage): string {
  const kind = kindOf(message)
  const time = formatMessageTime(message.created_at)
  const timePart = time ? `, время ${time}` : ''

  if (kind === 'news_card') {
    const source = message.source_name ? `, источник ${message.source_name}` : ''
    const title = message.title?.trim() || 'без заголовка'
    return `Новость: ${title}${source}${timePart}`
  }
  if (kind === 'story') {
    const title = message.title?.trim()
    return title
      ? `Вымысел, личная история: ${title}${timePart}`
      : `Вымысел, личная история${timePart}`
  }
  if (kind === 'user') {
    return `Сообщение Вы${timePart}`
  }
  return `Сообщение ${props.characterName}${timePart}`
}

function displayTitle(message: TimelineMessage): string | null {
  const title = message.title?.trim()
  return title ? title : null
}

function displayBody(message: TimelineMessage): string {
  const summary = message.summary?.trim()
  if (summary) return summary
  return message.content
}

function sourceLabel(message: TimelineMessage): string {
  const name = message.source_name?.trim()
  return name || 'Источник'
}

function hasSourceLink(message: TimelineMessage): boolean {
  return typeof message.original_url === 'string' && message.original_url.trim().length > 0
}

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

function statusText(status: Message['status']): string | null {
  switch (status) {
    case 'pending':
      return 'Загружается…'
    case 'failed':
      return 'Ошибка'
    case 'completed':
      return null
    default:
      return null
  }
}

const scrollRef = ref<HTMLElement | null>(null)
/** Stay pinned to the newest message unless the user scrolled up. */
const isPinnedToBottom = ref(true)

const BOTTOM_THRESHOLD_PX = 48

function updatePinnedState(): void {
  const el = scrollRef.value
  if (!el) return
  const distance = el.scrollHeight - el.scrollTop - el.clientHeight
  isPinnedToBottom.value = distance <= BOTTOM_THRESHOLD_PX
}

function scrollToBottom(): void {
  const el = scrollRef.value
  if (!el) return
  el.scrollTop = el.scrollHeight
}

function onScroll(): void {
  updatePinnedState()
}

watch(
  () => [props.messages.length, props.isTyping, showTyping.value],
  async () => {
    if (!isPinnedToBottom.value) return
    await nextTick()
    scrollToBottom()
  },
  { flush: 'post' },
)

watch(
  () => props.messages.map((message) => message.content).join('\u0000'),
  async () => {
    if (!isPinnedToBottom.value) return
    await nextTick()
    scrollToBottom()
  },
  { flush: 'post' },
)
</script>

<template>
  <div
    class="message-list"
    :class="{ 'message-list--empty': isEmpty }"
    ref="scrollRef"
    role="log"
    aria-live="polite"
    aria-relevant="additions"
    :aria-label="`Переписка с ${characterName}`"
    @scroll.passive="onScroll"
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

    <div v-else class="message-list__content">
      <template v-for="message in visibleMessages" :key="message.id">
        <article
          v-if="kindOf(message) === 'news_card'"
          class="timeline-card timeline-card--news"
          data-message-kind="news_card"
          :data-fiction="false"
          :aria-label="ariaLabelFor(message)"
        >
          <header class="timeline-card__header">
            <p class="timeline-card__kicker">
              <span class="timeline-card__badge timeline-card__badge--news">Новость</span>
              <span class="timeline-card__source">{{ sourceLabel(message) }}</span>
            </p>
            <time
              v-if="formatMessageTime(message.created_at)"
              class="timeline-card__time"
              :datetime="message.created_at"
            >
              <span class="sr-only">Время: </span>{{ formatMessageTime(message.created_at) }}
            </time>
          </header>

          <h3 v-if="displayTitle(message)" class="timeline-card__title">
            {{ displayTitle(message) }}
          </h3>
          <p class="timeline-card__body">{{ displayBody(message) }}</p>

          <footer class="timeline-card__footer">
            <a
              v-if="hasSourceLink(message)"
              class="timeline-card__link"
              :href="message.original_url || undefined"
              target="_blank"
              rel="noopener noreferrer"
            >
              Оригинал на {{ sourceLabel(message) }}
              <span class="sr-only">(откроется в новой вкладке)</span>
            </a>
            <span v-else class="timeline-card__link timeline-card__link--muted">
              Источник недоступен
            </span>
            <span
              v-if="statusText(message.status)"
              class="timeline-card__status"
              :data-status="message.status"
            >
              {{ statusText(message.status) }}
            </span>
          </footer>
        </article>

        <article
          v-else-if="kindOf(message) === 'story'"
          class="timeline-card timeline-card--story"
          data-message-kind="story"
          :data-fiction="true"
          :aria-label="ariaLabelFor(message)"
        >
          <header class="timeline-card__header">
            <p class="timeline-card__kicker">
              <span class="timeline-card__badge timeline-card__badge--story">Вымысел</span>
              <span class="timeline-card__source">личная история</span>
            </p>
            <time
              v-if="formatMessageTime(message.created_at)"
              class="timeline-card__time"
              :datetime="message.created_at"
            >
              <span class="sr-only">Время: </span>{{ formatMessageTime(message.created_at) }}
            </time>
          </header>

          <p class="timeline-card__note">Это вымышленная история персонажа, не новость.</p>
          <h3 v-if="displayTitle(message)" class="timeline-card__title">
            {{ displayTitle(message) }}
          </h3>
          <p class="timeline-card__body timeline-card__body--story">{{ displayBody(message) }}</p>
        </article>

        <MessageBubble
          v-else
          :message="message"
          :character-name="characterName"
        />
      </template>

      <TypingIndicator v-if="showTyping" :character-name="characterName" />
    </div>
  </div>
</template>

<style scoped>
.message-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  display: flex;
  flex-direction: column;
  padding: var(--space-md) var(--space-chat-gutter) var(--space-sm);
  background: var(--color-surface);
}

/* Bottom-align short conversations without breaking scrolling for long ones.
   Applying justify-content directly to the scroller clips overflowing content
   above the scrollable area, which makes the timeline unscrollable. */
.message-list__content {
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  gap: var(--space-message-gap);
  min-height: 100%;
  flex: 0 0 auto;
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

/* Timeline cards (news / story) */
.timeline-card {
  max-width: 94%;
  margin-right: auto;
  padding: var(--space-md);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface);
  color: var(--color-on-surface);
}

.timeline-card--news {
  border-left: 3px solid var(--color-primary);
  background: var(--color-surface);
}

.timeline-card--story {
  background: var(--color-fiction-bg);
  border: 1px dashed var(--color-fiction-line);
}

.timeline-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-sm);
  margin-bottom: var(--space-xs);
}

.timeline-card__kicker {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin: 0;
  min-width: 0;
  flex-wrap: wrap;
}

.timeline-card__badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 0.6px;
  text-transform: uppercase;
  border: 1px solid transparent;
}

.timeline-card__badge--news {
  color: var(--color-news);
  background: var(--color-news-container);
  border-color: color-mix(in srgb, var(--color-news) 18%, transparent);
}

.timeline-card__badge--story {
  color: var(--color-fiction);
  background: var(--color-fiction-container);
  border-color: color-mix(in srgb, var(--color-fiction-line) 55%, transparent);
}

.timeline-card__source {
  font: 500 10px/14px var(--font-mono);
  letter-spacing: 0.2px;
  color: var(--color-on-surface-variant);
  min-width: 0;
}

.timeline-card__time {
  flex: none;
  font: 500 10px/14px var(--font-mono);
  letter-spacing: 0.4px;
  color: var(--color-on-surface-variant);
  white-space: nowrap;
}

.timeline-card__title {
  margin: 0 0 6px;
  font: 600 14px/20px var(--font-heading);
  color: var(--color-on-surface);
}

.timeline-card__body {
  margin: 0;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.timeline-card__body--story {
  font-family: var(--font-heading);
  font-style: italic;
  line-height: 22px;
}

.timeline-card__note {
  margin: 0 0 var(--space-xs);
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.timeline-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  margin-top: var(--space-sm);
  flex-wrap: wrap;
}

.timeline-card__link {
  font: 600 12px/16px var(--font-sans);
  color: var(--color-primary);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.timeline-card__link:hover {
  color: var(--color-primary-pressed);
}

.timeline-card__link:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
  border-radius: 4px;
}

.timeline-card__link--muted {
  color: var(--color-on-surface-variant);
  text-decoration: none;
  font-weight: 500;
}

.timeline-card__status {
  font: 600 10px/14px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.timeline-card__status[data-status='pending'] {
  color: var(--color-typing);
}

.timeline-card__status[data-status='failed'] {
  color: var(--color-error);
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
</style>
