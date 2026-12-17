<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { createConversation, deleteConversation } from '@/api/conversations'
import { getSafeErrorMessage } from '@/api/client'
import ChatInput from '@/components/chat/ChatInput.vue'
import MessageList from '@/components/chat/MessageList.vue'
import ErrorBanner from '@/components/common/ErrorBanner.vue'
import InfoBanner from '@/components/common/InfoBanner.vue'
import { useCharactersStore } from '@/stores/characters'
import { useChatStore } from '@/stores/chat'
import type { FeedbackValue } from '@/types/style'

const FALLBACK_CHARACTER_NAME = 'Персонаж'
const CREATE_CHAT_ERROR = 'Не удалось создать чат. Попробуйте ещё раз.'

const charactersStore = useCharactersStore()
const chatStore = useChatStore()

const isCreatingConversation = ref(false)
const isDeletingConversation = ref(false)
const localError = ref<string | null>(null)

const selectedCharacter = computed(() => charactersStore.selectedCharacter)
const selectedCharacterId = computed(() => charactersStore.selectedCharacterId)
const characterName = computed(() => selectedCharacter.value?.name?.trim() || FALLBACK_CHARACTER_NAME)
const hasSelectedCharacter = computed(() => !!selectedCharacterId.value)

const conversations = computed(() => charactersStore.conversations)
const selectedConversationId = computed(() => charactersStore.selectedConversationId)
const hasConversations = computed(() => conversations.value.length > 0)
const hasSelectedConversation = computed(() => !!selectedConversationId.value)

const isBusy = computed(
  () => chatStore.isBusy || isCreatingConversation.value || isDeletingConversation.value,
)
const errorMessage = computed(() => localError.value ?? chatStore.errorMessage ?? charactersStore.error)
const noticeMessage = computed(() => chatStore.noticeMessage)

const inputPlaceholder = computed(() => `Написать ${characterName.value}…`)
const chatLabel = computed(() => `Чат с ${characterName.value}`)

const timelineMessages = computed(() =>
  chatStore.messages.map((message) => {
    if (message.role !== 'character') return message
    const feedback = chatStore.getFeedbackState(message.id)
    if (!feedback.selected && !feedback.pending && !feedback.error) {
      return message
    }
    return {
      ...message,
      feedback: {
        selected: feedback.selected,
        pending: feedback.pending,
      },
    }
  }),
)

function formatConversationLabel(title: string | null, createdAt: string, index: number): string {
  const trimmed = title?.trim()
  if (trimmed) return trimmed
  const date = new Date(createdAt)
  if (!Number.isNaN(date.getTime())) {
    return `Чат от ${date.toLocaleDateString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    })}`
  }
  return `Чат ${index + 1}`
}

function clearLocalError(): void {
  localError.value = null
}

async function ensureConversationSelection(characterId: string): Promise<void> {
  await charactersStore.loadConversations(characterId)
  if (charactersStore.selectedCharacterId !== characterId) return

  const currentId = charactersStore.selectedConversationId
  const exists = currentId
    ? charactersStore.conversations.some((conversation) => conversation.id === currentId)
    : false

  if (!exists) {
    const first = charactersStore.conversations[0] ?? null
    charactersStore.selectConversation(first?.id ?? null)
  }
}

async function syncChatToSelection(conversationId: string | null): Promise<void> {
  chatStore.setActiveConversation(conversationId)
  if (!conversationId) return
  try {
    await chatStore.loadHistory(conversationId)
  } catch {
    // Error is stored in chatStore for the banner.
  }
}

watch(
  selectedCharacterId,
  async (characterId) => {
    clearLocalError()
    chatStore.reset()
    if (!characterId) {
      return
    }
    try {
      await ensureConversationSelection(characterId)
      await syncChatToSelection(charactersStore.selectedConversationId)
    } catch (err) {
      localError.value = getSafeErrorMessage(err)
    }
  },
  { immediate: true },
)

watch(selectedConversationId, async (conversationId, previousId) => {
  if (conversationId === previousId) return
  // When character watcher already synced the same conversation, avoid duplicate load.
  if (chatStore.activeConversationId === conversationId && conversationId !== null) return
  clearLocalError()
  await syncChatToSelection(conversationId)
})

async function onCreateConversation(): Promise<void> {
  const characterId = selectedCharacterId.value
  if (!characterId || isCreatingConversation.value) return

  clearLocalError()
  isCreatingConversation.value = true
  try {
    const response = await createConversation(characterId, {})
    if (charactersStore.selectedCharacterId !== characterId) return
    await charactersStore.loadConversations(characterId)
    if (charactersStore.selectedCharacterId !== characterId) return
    const createdId = response.conversation.id
    const exists = charactersStore.conversations.some((c) => c.id === createdId)
    charactersStore.selectConversation(exists ? createdId : (charactersStore.conversations[0]?.id ?? null))
    await syncChatToSelection(charactersStore.selectedConversationId)
  } catch (err) {
    localError.value = getSafeErrorMessage(err) || CREATE_CHAT_ERROR
  } finally {
    isCreatingConversation.value = false
  }
}

async function onDeleteConversation(): Promise<void> {
  const characterId = selectedCharacterId.value
  const conversationId = selectedConversationId.value
  if (!characterId || !conversationId || isDeletingConversation.value) return

  const conversation = conversations.value.find((item) => item.id === conversationId)
  const index = conversations.value.findIndex((item) => item.id === conversationId)
  const label = conversation
    ? formatConversationLabel(conversation.title, conversation.created_at, index)
    : 'этот чат'
  const confirmed = window.confirm(
    `Удалить чат «${label}»? Все сообщения этого чата будут удалены.`,
  )
  if (!confirmed) return

  clearLocalError()
  isDeletingConversation.value = true
  try {
    await deleteConversation(conversationId)
    if (charactersStore.selectedCharacterId !== characterId) return

    await charactersStore.loadConversations(characterId)
    if (charactersStore.selectedCharacterId !== characterId) return

    chatStore.reset()
    const nextId = charactersStore.conversations[0]?.id ?? null
    charactersStore.selectConversation(nextId)
    await syncChatToSelection(nextId)
  } catch (err) {
    localError.value = getSafeErrorMessage(err) || 'Не удалось удалить чат. Попробуйте ещё раз.'
  } finally {
    isDeletingConversation.value = false
  }
}

function onSelectConversation(conversationId: string): void {
  if (!conversationId || conversationId === selectedConversationId.value) return
  clearLocalError()
  charactersStore.selectConversation(conversationId)
}

function onSubmit(content: string): void {
  void chatStore.sendMessage(content).catch(() => {
    // Error text is stored in chatStore for ErrorBanner.
  })
}

function hasFailedReply(): boolean {
  for (let i = chatStore.messages.length - 1; i >= 0; i -= 1) {
    const message = chatStore.messages[i]
    if (
      message.role === 'character' &&
      message.status === 'failed' &&
      message.reply_to_message_id &&
      (message as { type?: string }).type !== 'news_card'
    ) {
      return true
    }
  }
  return false
}

function onRetry(): void {
  if (localError.value && !chatStore.errorMessage) {
    // Local (conversation creation/selection) error: retry by reloading conversations.
    const characterId = selectedCharacterId.value
    if (characterId) {
      clearLocalError()
      void ensureConversationSelection(characterId)
        .then(() => syncChatToSelection(charactersStore.selectedConversationId))
        .catch((err) => {
          localError.value = getSafeErrorMessage(err)
        })
    }
    return
  }

  if (hasFailedReply()) {
    void chatStore.retryLastFailed().catch(() => {
      // Error text is stored in chatStore for ErrorBanner.
    })
    return
  }

  const conversationId = selectedConversationId.value
  if (conversationId) {
    chatStore.clearError()
    void chatStore.loadHistory(conversationId).catch(() => {
      // Error text is stored in chatStore for ErrorBanner.
    })
  }
}

function dismissNotice(): void {
  chatStore.dismissNotice()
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
  const bubbleText = article.querySelector('.message-bubble__content')?.textContent?.trim() ?? ''
  if (!bubbleText) return null
  const match = [...chatStore.messages]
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

  try {
    await chatStore.submitFeedback(messageId, value)
  } catch {
    // Feedback error is stored per-message in chatStore.
  }
}
</script>

<template>
  <section class="chat-panel" :aria-label="hasSelectedCharacter ? chatLabel : 'Чат'">
    <header class="chat-panel__header">
      <div class="chat-panel__title-block">
        <p class="chat-panel__eyebrow">Переписка</p>
        <h1 class="chat-panel__title">
          {{ hasSelectedCharacter ? characterName : 'Чат' }}
        </h1>
      </div>
      <p v-if="hasSelectedConversation" class="chat-panel__meta">
        <span class="chat-panel__status-dot" aria-hidden="true" />
        отвечает обычно за минуту
      </p>
    </header>

    <div v-if="hasSelectedCharacter" class="chat-panel__picker" aria-label="Выбор чата">
      <div class="chat-panel__picker-top">
        <label class="chat-panel__picker-label" for="conversation-picker">Чат</label>
        <div class="chat-panel__picker-actions">
          <button
            type="button"
            class="chat-panel__new-chat"
            :disabled="isCreatingConversation || isDeletingConversation"
            @click="onCreateConversation"
          >
            {{ isCreatingConversation ? 'Создаём…' : 'Новый чат' }}
          </button>
          <button
            type="button"
            class="chat-panel__delete-chat"
            :disabled="!hasSelectedConversation || isDeletingConversation || isCreatingConversation"
            @click="onDeleteConversation"
          >
            {{ isDeletingConversation ? 'Удаляем…' : 'Удалить чат' }}
          </button>
        </div>
      </div>

      <div v-if="hasConversations" class="chat-panel__picker-row">
        <select
          id="conversation-picker"
          class="chat-panel__select"
          :value="selectedConversationId ?? ''"
          :disabled="isCreatingConversation || isDeletingConversation"
          @change="onSelectConversation(($event.target as HTMLSelectElement).value)"
        >
          <option v-if="!selectedConversationId" value="" disabled>
            Выберите чат
          </option>
          <option
            v-for="(conversation, index) in conversations"
            :key="conversation.id"
            :value="conversation.id"
          >
            {{ formatConversationLabel(conversation.title, conversation.created_at, index) }}
          </option>
        </select>
      </div>

      <p v-else class="chat-panel__picker-empty">
        У этого персонажа пока нет чатов.
      </p>
    </div>

    <div v-if="!hasSelectedCharacter" class="chat-panel__state" role="status">
      <p class="chat-panel__state-title">Выберите персонажа</p>
      <p class="chat-panel__state-body">
        Чтобы начать переписку, выберите персонажа слева или создайте нового.
      </p>
    </div>

    <div
      v-else-if="!hasConversations"
      class="chat-panel__state"
      role="status"
      aria-live="polite"
    >
      <p class="chat-panel__state-title">Пока нет чатов</p>
      <p class="chat-panel__state-body">
        Создайте чат с {{ characterName }}, чтобы начать переписку.
      </p>
      <button
        type="button"
        class="chat-panel__create-cta"
        :disabled="isCreatingConversation"
        @click="onCreateConversation"
      >
        {{ isCreatingConversation ? 'Создаём…' : 'Создать чат' }}
      </button>
      <div v-if="errorMessage" class="chat-panel__inline-error">
        <ErrorBanner :message="errorMessage" @retry="onRetry" />
      </div>
    </div>

    <template v-else-if="hasSelectedConversation">
      <div class="chat-panel__timeline" @click="onFeedbackClick">
        <MessageList
          :messages="timelineMessages"
          :is-typing="chatStore.isTyping"
          :character-name="characterName"
        />
      </div>

      <div v-if="noticeMessage" class="chat-panel__notice">
        <InfoBanner :message="noticeMessage" @dismiss="dismissNotice" />
      </div>

      <div v-if="errorMessage" class="chat-panel__error">
        <ErrorBanner :message="errorMessage" @retry="onRetry" />
      </div>

      <ChatInput
        :disabled="isBusy"
        :placeholder="inputPlaceholder"
        @submit="onSubmit"
      />
    </template>

    <div v-else class="chat-panel__state" role="status">
      <p class="chat-panel__state-title">Выберите чат</p>
      <p class="chat-panel__state-body">
        Выберите чат из списка выше или создайте новый.
      </p>
      <div v-if="errorMessage" class="chat-panel__inline-error">
        <ErrorBanner :message="errorMessage" @retry="onRetry" />
      </div>
    </div>
  </section>
</template>

<style scoped>
.chat-panel {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  height: 100%;
  background: var(--color-surface);
  color: var(--color-on-surface);
}

.chat-panel__header {
  flex: none;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: var(--space-md);
  padding: var(--space-lg) var(--space-chat-gutter) 13px;
  border-bottom: 1px solid var(--color-divider);
}

.chat-panel__eyebrow {
  margin: 0;
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.chat-panel__title {
  margin: 2px 0 0;
  font: 600 22px/28px var(--font-heading);
  letter-spacing: -0.2px;
  color: var(--color-on-surface);
}

.chat-panel__meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0;
  padding-bottom: 2px;
  font: 400 10px/14px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.chat-panel__status-dot {
  width: 7px;
  height: 7px;
  border-radius: var(--radius-full);
  background: var(--color-online);
}

.chat-panel__picker {
  flex: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-chat-gutter);
  border-bottom: 1px solid var(--color-divider);
  background: var(--color-surface2);
}

.chat-panel__picker-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
}

.chat-panel__picker-label {
  font: 600 11px/16px var(--font-sans);
  letter-spacing: 0.2px;
  color: var(--color-on-surface-variant);
  text-transform: uppercase;
}

.chat-panel__picker-row {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  min-width: 0;
}

.chat-panel__select {
  min-width: 180px;
  max-width: 320px;
  width: 100%;
  padding: 8px 10px;
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-on-surface);
  font: 400 13px/18px var(--font-sans);
}

.chat-panel__select:focus {
  outline: none;
  border-color: var(--color-primary);
}

.chat-panel__picker-empty {
  margin: 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.chat-panel__picker-actions {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  flex-wrap: wrap;
}

.chat-panel__new-chat,
.chat-panel__delete-chat,
.chat-panel__create-cta {
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-on-surface);
  font: 500 12px/16px var(--font-sans);
  padding: 7px 12px;
  cursor: pointer;
}

.chat-panel__delete-chat {
  color: var(--color-error);
  border-color: color-mix(in srgb, var(--color-error) 45%, var(--color-outline-variant));
}

.chat-panel__new-chat:hover:not(:disabled),
.chat-panel__create-cta:hover:not(:disabled) {
  border-color: var(--color-primary);
  color: var(--color-primary);
}

.chat-panel__delete-chat:hover:not(:disabled) {
  border-color: var(--color-error);
  color: var(--color-error);
}

.chat-panel__new-chat:disabled,
.chat-panel__delete-chat:disabled,
.chat-panel__create-cta:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.chat-panel__create-cta {
  margin-top: var(--space-sm);
  background: var(--color-primary);
  border-color: var(--color-primary);
  color: var(--color-on-primary);
}

.chat-panel__create-cta:hover:not(:disabled) {
  background: var(--color-primary-pressed);
  border-color: var(--color-primary-pressed);
  color: var(--color-on-primary);
}

.chat-panel__state {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  gap: var(--space-xs);
  padding: var(--space-xl) var(--space-chat-gutter);
}

.chat-panel__state-title {
  margin: 0;
  font: 600 16px/22px var(--font-heading);
  color: var(--color-on-surface);
}

.chat-panel__state-body {
  margin: 0;
  max-width: 420px;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.chat-panel__timeline {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1 1 auto;
}

.chat-panel__notice,
.chat-panel__error {
  flex: none;
  padding: 0 var(--space-chat-gutter) var(--space-sm);
}

.chat-panel__inline-error {
  width: 100%;
  max-width: 520px;
  margin-top: var(--space-sm);
}

@media (max-width: 720px) {
  .chat-panel__picker-row {
    flex-direction: column;
    align-items: stretch;
  }

  .chat-panel__select {
    max-width: none;
  }
}

@media (max-width: 720px) {
  .chat-panel__new-chat,
  .chat-panel__delete-chat,
  .chat-panel__create-cta {
    /* Comfortable touch targets on phones. */
    min-height: 44px;
    padding: 11px 14px;
  }
}
</style>
