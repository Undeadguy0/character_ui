<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { submitStyleFeedback } from '@/api/style'
import { ApiError } from '@/api/client'
import ChatInput from '@/components/chat/ChatInput.vue'
import MessageList from '@/components/chat/MessageList.vue'
import ErrorBanner from '@/components/common/ErrorBanner.vue'
import InfoBanner from '@/components/common/InfoBanner.vue'
import { useChatStream } from '@/composables/useChatStream'
import type { Message } from '@/types/chat'
import type { FeedbackValue } from '@/types/style'

const CHARACTER_NAME = 'Мира'
const FEEDBACK_ERROR = 'Не удалось сохранить оценку. Попробуйте ещё раз.'

type FeedbackState = {
  selected: FeedbackValue | null
  pending: boolean
  error: string | null
}

type FeedbackAwareMessage = Message & {
  feedback?:
    | FeedbackValue
    | {
        selected?: FeedbackValue | null
        value?: FeedbackValue | null
        pending?: boolean
      }
    | null
}

const {
  messages,
  isTyping,
  isBusy,
  errorMessage,
  noticeMessage,
  dismissNotice,
  loadHistory,
  sendMessage,
  retryLastFailed,
} = useChatStream()

const feedbackByMessageId = ref<Record<string, FeedbackState>>({})

const timelineMessages = computed<FeedbackAwareMessage[]>(() =>
  messages.value.map((message) => {
    const local = feedbackByMessageId.value[message.id]
    const existing = (message as FeedbackAwareMessage).feedback
    if (!local && existing === undefined) {
      return message as FeedbackAwareMessage
    }

    const selectedFromExisting =
      existing === 'up' || existing === 'down'
        ? existing
        : existing && typeof existing === 'object'
          ? existing.selected ?? existing.value ?? null
          : null
    const pendingFromExisting =
      !!(existing && typeof existing === 'object' && existing.pending)

    return {
      ...(message as FeedbackAwareMessage),
      feedback: {
        selected: local?.selected ?? selectedFromExisting,
        pending: local?.pending ?? pendingFromExisting,
      },
    }
  }),
)

onMounted(() => {
  void loadHistory().catch(() => {
    // Error text is stored on the composable for ErrorBanner.
  })
})

function onSubmit(content: string): void {
  void sendMessage(content).catch(() => {
    // Error text is stored on the composable for ErrorBanner.
  })
}

function onRetry(): void {
  void retryLastFailed().catch(() => {
    // Error text is stored on the composable for ErrorBanner.
  })
}

function ensureFeedbackState(messageId: string): FeedbackState {
  const current = feedbackByMessageId.value[messageId]
  if (current) return current
  const created: FeedbackState = { selected: null, pending: false, error: null }
  feedbackByMessageId.value = { ...feedbackByMessageId.value, [messageId]: created }
  return created
}

function setFeedbackState(messageId: string, patch: Partial<FeedbackState>): void {
  const current = ensureFeedbackState(messageId)
  feedbackByMessageId.value = {
    ...feedbackByMessageId.value,
    [messageId]: { ...current, ...patch },
  }
}

function readFeedbackValue(button: HTMLElement): FeedbackValue | null {
  const raw =
    button.dataset.feedback ??
    button.getAttribute('data-feedback') ??
    button.getAttribute('aria-label') ??
    button.textContent ??
    ''
  if (/up|👍|полез/i.test(raw) && !/не\s*нрав|неполез|down|👎/i.test(raw)) return 'up'
  if (/down|👎|не\s*нрав|неполез/i.test(raw)) return 'down'
  return null
}

function findMessageIdForButton(button: HTMLElement): string | null {
  const direct = button.closest<HTMLElement>('[data-message-id]')
  if (direct?.dataset.messageId) return direct.dataset.messageId

  const article = button.closest<HTMLElement>('[aria-label]')
  if (!article) return null
  const label = article.getAttribute('aria-label') ?? ''
  // Fallback: match rendered message by role+timestamp is unreliable; prefer mapped DOM order.
  // MessageBubble doesn't expose data-message-id, so try to locate by content match.
  const bubbleText = article.querySelector('.message-bubble__content')?.textContent?.trim() ?? ''
  if (!bubbleText) return null
  const match = [...messages.value]
    .reverse()
    .find((m) => m.role === 'character' && m.content.trim() === bubbleText)
  return match?.id ?? null
}

async function onFeedbackClick(event: MouseEvent): Promise<void> {
  const target = event.target
  if (!(target instanceof HTMLElement)) return
  const button = target.closest<HTMLButtonElement>('.message-bubble__feedback-btn')
  if (!button || button.disabled) return

  const messageId = findMessageIdForButton(button)
  const value = readFeedbackValue(button)
  if (!messageId || !value) return

  const current = ensureFeedbackState(messageId)
  if (current.pending || current.selected === value) return

  setFeedbackState(messageId, { pending: true, error: null })
  try {
    await submitStyleFeedback({ message_id: messageId, value })
    setFeedbackState(messageId, { selected: value, pending: false, error: null })
  } catch (err) {
    const message = err instanceof ApiError ? err.message : FEEDBACK_ERROR
    setFeedbackState(messageId, { pending: false, error: message || FEEDBACK_ERROR })
  }
}
</script>

<template>
  <section class="chat-view" aria-label="Чат с Мирой">
    <header class="chat-view__header">
      <div class="chat-view__title-block">
        <p class="chat-view__eyebrow">Переписка</p>
        <h1 class="chat-view__title">{{ CHARACTER_NAME }}</h1>
      </div>
      <p class="chat-view__meta">
        <span class="chat-view__status-dot" aria-hidden="true" />
        отвечает обычно за минуту
      </p>
    </header>

    <div class="chat-view__timeline" @click="onFeedbackClick">
      <MessageList
        :messages="timelineMessages"
        :is-typing="isTyping"
        :character-name="CHARACTER_NAME"
      />
    </div>

    <div v-if="noticeMessage" class="chat-view__notice">
      <InfoBanner :message="noticeMessage" @dismiss="dismissNotice" />
    </div>

    <div v-if="errorMessage" class="chat-view__error">
      <ErrorBanner :message="errorMessage" @retry="onRetry" />
    </div>

    <ChatInput :disabled="isBusy" @submit="onSubmit" />
  </section>
</template>

<style scoped>
.chat-view {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  height: 100%;
  background: var(--color-surface);
  color: var(--color-on-surface);
}

.chat-view__header {
  flex: none;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: var(--space-md);
  padding: var(--space-lg) var(--space-chat-gutter) 13px;
  border-bottom: 1px solid var(--color-divider);
}

.chat-view__eyebrow {
  margin: 0;
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.chat-view__title {
  margin: 2px 0 0;
  font: 600 22px/28px var(--font-heading);
  letter-spacing: -0.2px;
  color: var(--color-on-surface);
}

.chat-view__meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0;
  padding-bottom: 2px;
  font: 400 10px/14px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.chat-view__status-dot {
  width: 7px;
  height: 7px;
  border-radius: var(--radius-full);
  background: var(--color-online);
}

.chat-view__notice,
.chat-view__error {
  flex: none;
  padding: 0 var(--space-chat-gutter) var(--space-sm);
}

.chat-view__timeline {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1 1 auto;
}
</style>
