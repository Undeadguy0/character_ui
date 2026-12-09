<script setup lang="ts">
import { onMounted } from 'vue'

import ChatInput from '@/components/chat/ChatInput.vue'
import MessageList from '@/components/chat/MessageList.vue'
import ErrorBanner from '@/components/common/ErrorBanner.vue'
import InfoBanner from '@/components/common/InfoBanner.vue'
import { useChatStream } from '@/composables/useChatStream'

const CHARACTER_NAME = 'Мира'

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

    <MessageList
      :messages="messages"
      :is-typing="isTyping"
      :character-name="CHARACTER_NAME"
    />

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
</style>
