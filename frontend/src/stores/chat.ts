import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import {
  getReplyStreamPath,
  listMessages,
  openReplyStream,
  retryReply,
  sendMessage as postMessage,
} from '@/api/chat'
import { ApiError } from '@/api/client'
import { submitStyleFeedback } from '@/api/style'
import { useCharactersStore } from '@/stores/characters'
import { useMoodStore } from '@/stores/mood'
import type {
  ErrorObject,
  Message,
  MessageStatus,
  ReplyChunkPayload,
  ReplyCompletedPayload,
  ReplyFailedPayload,
  ReplyStartedPayload,
} from '@/types/chat'
import type { FeedbackValue } from '@/types/style'

const DEFAULT_ERROR = 'Не удалось выполнить запрос. Попробуйте ещё раз.'
const EMPTY_MESSAGE_ERROR = 'Введите непустое сообщение.'
const DISCONNECT_ERROR = 'Соединение прервано. Попробуйте ещё раз.'
const DISCONNECT_CODE = 'stream_disconnected'
const NO_CONVERSATION_ERROR = 'Выберите чат, чтобы продолжить.'

/** API message shape including chat timeline extension fields (news cards / stories). */
export interface ApiChatMessage extends Message {
  type?: 'message' | 'news_card'
  source_name?: string | null
  original_url?: string | null
  title?: string | null
  summary?: string | null
  is_fiction?: boolean | null
}

/** Timeline item kind rendered by the chat UI. */
export type ChatTimelineKind = 'user' | 'character' | 'news_card' | 'story'

/** Per-character-message feedback state stored by message id. */
export interface FeedbackState {
  message_id: string
  /** Selected feedback value, when the user has chosen one. */
  selected: FeedbackValue | null
  /** True while feedback request is in flight. */
  pending: boolean
  /** User-safe error when feedback submission fails. */
  error: string | null
}

/** UI-facing chat timeline item mapped from API messages / local stream state. */
export interface ChatTimelineItem {
  kind: ChatTimelineKind
  id: string
  created_at: string
  status: MessageStatus
  content: string
  role: Message['role']
  reply_to_message_id?: string | null
  /** Story/news title when available. */
  title?: string | null
  /** Story/news summary when available. */
  summary?: string | null
  /** Real-news source name (news cards only). */
  source_name?: string | null
  /** Real-news original URL (news cards only). */
  source_url?: string | null
  /** True for fictional story items; false for real news cards; null/undefined for normal messages. */
  is_fiction: boolean | null
  /** Feedback state for character messages (thumb up/down). */
  feedback: FeedbackState | null
  /** User-safe error for failed replies. */
  error: ErrorObject | null
}

interface EvaluationUnavailablePayload {
  message: string
  reason_code?: string | null
}

interface StreamUrlCarrier {
  stream_url?: string
}

function toUserError(err: unknown): string {
  if (err instanceof ApiError) {
    return err.message
  }
  if (err instanceof Error && err.message) {
    return err.message
  }
  return DEFAULT_ERROR
}

function parseJsonData<T>(raw: string): T | null {
  try {
    return JSON.parse(raw) as T
  } catch {
    return null
  }
}

function isNewsCardMessage(message: ApiChatMessage): boolean {
  return message.type === 'news_card'
}

function isStoryMessage(message: ApiChatMessage): boolean {
  // Fictional story timeline items are explicitly labeled fiction and are not real news cards.
  return message.is_fiction === true && !isNewsCardMessage(message)
}

function timelineKindForMessage(message: ApiChatMessage): ChatTimelineKind {
  if (isNewsCardMessage(message)) return 'news_card'
  if (isStoryMessage(message)) return 'story'
  return message.role === 'user' ? 'user' : 'character'
}

function defaultFeedbackState(messageId: string): FeedbackState {
  return {
    message_id: messageId,
    selected: null,
    pending: false,
    error: null,
  }
}

/**
 * Chat store: conversation-scoped timeline source of truth.
 *
 * Responsibilities:
 * - hold the active conversation context (no implicit default chat)
 * - load/persist timeline messages for the selected conversation
 * - map API messages to ChatTimelineItem view models
 * - manage SSE reply lifecycle (typing/streaming/completed/failed)
 * - preserve partial-failure behavior and prevent duplicate user message on retry
 * - store per-character-message feedback state (selected/pending/error)
 */
export const useChatStore = defineStore('chat', () => {
  const activeConversationId = ref<string | null>(null)
  const messages = ref<ApiChatMessage[]>([])
  const isLoading = ref(false)
  const isTyping = ref(false)
  const isSending = ref(false)
  const isStreaming = ref(false)
  /** User-safe error shown by the chat UI (load/send/stream/retry failures). */
  const error = ref<string | null>(null)
  /** Non-blocking informational notice (e.g. evaluation unavailable SSE). */
  const noticeMessage = ref<string | null>(null)
  /** Feedback UI state keyed by character message id. */
  const feedbackByMessageId = ref<Record<string, FeedbackState>>({})

  let activeStream: EventSource | null = null
  /** Character reply message id for the active stream (from reply_started). */
  let activeReplyMessageId: string | null = null
  /** User message id whose reply stream is open. */
  let activeUserMessageId: string | null = null
  /** User message id of the latest failed reply (for retryLastFailed). */
  let lastFailedUserMessageId: string | null = null

  const isBusy = computed(
    () => isLoading.value || isSending.value || isTyping.value || isStreaming.value,
  )

  const isEmpty = computed(() => !isLoading.value && messages.value.length === 0)

  const timeline = computed<ChatTimelineItem[]>(() =>
    messages.value.map((message) => {
      const kind = timelineKindForMessage(message)
      const feedback =
        kind === 'character'
          ? feedbackByMessageId.value[message.id] ?? defaultFeedbackState(message.id)
          : null

      return {
        kind,
        id: message.id,
        created_at: message.created_at,
        status: message.status,
        content: message.content,
        role: message.role,
        reply_to_message_id: message.reply_to_message_id ?? null,
        title: message.title ?? null,
        summary: message.summary ?? null,
        source_name: isNewsCardMessage(message) ? message.source_name ?? null : null,
        source_url: isNewsCardMessage(message) ? message.original_url ?? null : null,
        is_fiction: isNewsCardMessage(message) ? false : message.is_fiction ?? null,
        feedback,
        error: message.error ?? null,
      }
    }),
  )

  /** Compatibility alias for components expecting a generic error message field. */
  const errorMessage = computed(() => error.value)

  function clearError(): void {
    error.value = null
  }

  function dismissNotice(): void {
    noticeMessage.value = null
  }

  /**
   * Refresh mood/journal after chat completion or evaluation-related events.
   * Runs in background so chat UI is not blocked or broken by mood refresh errors.
   */
  function refreshMoodAfterChatEvent(): void {
    try {
      const moodStore = useMoodStore()
      void moodStore.refreshSilently()
    } catch {
      // Pinia may not be active in isolated contexts; ignore to preserve chat behavior.
    }
  }

  function closeStream(): void {
    if (activeStream) {
      activeStream.close()
      activeStream = null
    }
  }

  function resetInFlightFlags(): void {
    isTyping.value = false
    isStreaming.value = false
    isSending.value = false
  }

  function clearTimelineState(): void {
    closeStream()
    messages.value = []
    isLoading.value = false
    resetInFlightFlags()
    error.value = null
    noticeMessage.value = null
    feedbackByMessageId.value = {}
    activeReplyMessageId = null
    activeUserMessageId = null
    lastFailedUserMessageId = null
  }

  function reset(): void {
    clearTimelineState()
    activeConversationId.value = null
  }

  /**
   * Set the active conversation context. Passing null clears the selection.
   * Timeline/stream state is reset to avoid leaking data between chats.
   */
  function setActiveConversation(conversationId: string | null): void {
    if (activeConversationId.value === conversationId) {
      return
    }
    activeConversationId.value = conversationId
    clearTimelineState()
  }

  function findMessageIndex(id: string): number {
    return messages.value.findIndex((m) => m.id === id)
  }

  function replaceMessage(id: string, next: ApiChatMessage): void {
    const idx = findMessageIndex(id)
    if (idx === -1) {
      messages.value.push(next)
      return
    }
    messages.value[idx] = next
  }

  function ensureFeedbackState(messageId: string): FeedbackState {
    const existing = feedbackByMessageId.value[messageId]
    if (existing) return existing
    const created = defaultFeedbackState(messageId)
    feedbackByMessageId.value = {
      ...feedbackByMessageId.value,
      [messageId]: created,
    }
    return created
  }

  function setFeedbackState(messageId: string, patch: Partial<FeedbackState>): void {
    const current = ensureFeedbackState(messageId)
    feedbackByMessageId.value = {
      ...feedbackByMessageId.value,
      [messageId]: {
        ...current,
        ...patch,
        message_id: messageId,
      },
    }
  }

  /**
   * Mark local failed/pending character reply for a user message as pending.
   * Keeps the existing reply slot to preserve partial-failure behavior.
   */
  function markReplyPendingForUser(userMessageId: string): void {
    for (let i = messages.value.length - 1; i >= 0; i -= 1) {
      const current = messages.value[i]
      if (
        current.role === 'character' &&
        current.reply_to_message_id === userMessageId &&
        (current.status === 'failed' || current.status === 'pending') &&
        current.type !== 'news_card'
      ) {
        replaceMessage(current.id, {
          ...current,
          content: '',
          status: 'pending',
          error: null,
        })
        return
      }
    }
  }

  function markReplyFailed(
    replyMessageId: string,
    userMessageId: string,
    code: string,
    message: string,
  ): void {
    const idx = findMessageIndex(replyMessageId)
    if (idx !== -1) {
      const current = messages.value[idx]
      replaceMessage(replyMessageId, {
        ...current,
        content: '',
        status: 'failed',
        error: { code, message },
      })
    } else {
      messages.value.push({
        id: replyMessageId,
        role: 'character',
        content: '',
        status: 'failed',
        reply_to_message_id: userMessageId,
        error: { code, message },
        created_at: new Date().toISOString(),
        type: 'message',
        is_fiction: false,
      })
    }
  }

  function findAutoRestartUserMessageId(): string | null {
    if (messages.value.length === 0) {
      return null
    }
    const last = messages.value[messages.value.length - 1]
    if (last.role === 'character') {
      if (last.status === 'pending' && last.reply_to_message_id) {
        return last.reply_to_message_id
      }
      return null
    }
    if (last.role === 'user') {
      return last.id
    }
    return null
  }

  function findLatestFailedUserMessageId(): string | null {
    if (lastFailedUserMessageId) {
      return lastFailedUserMessageId
    }
    for (let i = messages.value.length - 1; i >= 0; i -= 1) {
      const current = messages.value[i]
      if (
        current.role === 'character' &&
        current.status === 'failed' &&
        current.reply_to_message_id &&
        current.type !== 'news_card'
      ) {
        return current.reply_to_message_id
      }
    }
    return null
  }

  function handleReplyStarted(payload: ReplyStartedPayload): void {
    activeReplyMessageId = payload.reply_message_id
    activeUserMessageId = payload.message_id

    const existingIdx = findMessageIndex(payload.reply_message_id)
    if (existingIdx !== -1) {
      const current = messages.value[existingIdx]
      replaceMessage(payload.reply_message_id, {
        ...current,
        role: 'character',
        content: '',
        status: 'pending',
        reply_to_message_id: payload.message_id,
        error: null,
        type: current.type ?? 'message',
      })
      return
    }

    // Prefer updating an existing failed/pending reply for the same user message.
    markReplyPendingForUser(payload.message_id)
    const pendingIdx = messages.value.findIndex(
      (m) =>
        m.role === 'character' &&
        m.reply_to_message_id === payload.message_id &&
        m.status === 'pending' &&
        m.type !== 'news_card',
    )
    if (pendingIdx !== -1) {
      const current = messages.value[pendingIdx]
      messages.value[pendingIdx] = {
        ...current,
        id: payload.reply_message_id,
        content: '',
        status: 'pending',
        error: null,
      }
      return
    }

    messages.value.push({
      id: payload.reply_message_id,
      role: 'character',
      content: '',
      status: 'pending',
      reply_to_message_id: payload.message_id,
      error: null,
      created_at: new Date().toISOString(),
      type: 'message',
      is_fiction: false,
    })
  }

  function handleReplyChunk(payload: ReplyChunkPayload): void {
    isStreaming.value = true
    const idx = findMessageIndex(payload.reply_message_id)
    if (idx === -1) {
      messages.value.push({
        id: payload.reply_message_id,
        role: 'character',
        content: payload.delta,
        status: 'pending',
        reply_to_message_id: payload.message_id,
        error: null,
        created_at: new Date().toISOString(),
        type: 'message',
        is_fiction: false,
      })
      activeReplyMessageId = payload.reply_message_id
      activeUserMessageId = payload.message_id
      return
    }
    const current = messages.value[idx]
    replaceMessage(payload.reply_message_id, {
      ...current,
      content: `${current.content}${payload.delta}`,
      status: 'pending',
      error: null,
    })
  }

  function handleReplyCompleted(payload: ReplyCompletedPayload): void {
    const idx = findMessageIndex(payload.reply_message_id)
    if (idx === -1) {
      messages.value.push({
        id: payload.reply_message_id,
        role: 'character',
        content: payload.content,
        status: 'completed',
        reply_to_message_id: payload.message_id,
        error: null,
        created_at: new Date().toISOString(),
        type: 'message',
        is_fiction: false,
      })
    } else {
      const current = messages.value[idx]
      replaceMessage(payload.reply_message_id, {
        ...current,
        content: payload.content,
        status: 'completed',
        error: null,
      })
    }
    error.value = null
    lastFailedUserMessageId = null
    activeReplyMessageId = null
    activeUserMessageId = null
    closeStream()
    resetInFlightFlags()
    // Reply completion means evaluation may have produced mood/journal updates.
    refreshMoodAfterChatEvent()
  }

  function handleReplyFailed(payload: ReplyFailedPayload): void {
    markReplyFailed(
      payload.reply_message_id,
      payload.message_id,
      payload.error.code,
      payload.error.message,
    )
    error.value = payload.error.message
    lastFailedUserMessageId = payload.message_id
    activeReplyMessageId = null
    activeUserMessageId = null
    closeStream()
    resetInFlightFlags()
  }

  function handleEvaluationUnavailable(payload: EvaluationUnavailablePayload): void {
    if (typeof payload.message !== 'string' || !payload.message.trim()) {
      return
    }
    noticeMessage.value = payload.message
    // Evaluation event (unavailable) still signals end of evaluation attempt; refresh
    // keeps mood/journal consistent with server state.
    refreshMoodAfterChatEvent()
  }

  function handleStreamDisconnect(): void {
    if (!activeStream) {
      return
    }
    closeStream()

    const userMessageId = activeUserMessageId
    const replyMessageId = activeReplyMessageId

    if (replyMessageId) {
      const idx = findMessageIndex(replyMessageId)
      if (idx !== -1 && messages.value[idx].status === 'pending') {
        markReplyFailed(
          replyMessageId,
          userMessageId ?? messages.value[idx].reply_to_message_id ?? '',
          DISCONNECT_CODE,
          DISCONNECT_ERROR,
        )
      }
    }

    if (userMessageId) {
      lastFailedUserMessageId = userMessageId
    }
    if (!error.value) {
      error.value = DISCONNECT_ERROR
    }

    activeReplyMessageId = null
    activeUserMessageId = null
    resetInFlightFlags()
  }

  function attachStreamHandlers(stream: EventSource): void {
    stream.addEventListener('reply_started', ((event: MessageEvent<string>) => {
      const payload = parseJsonData<ReplyStartedPayload>(event.data)
      if (!payload?.reply_message_id) {
        return
      }
      handleReplyStarted(payload)
    }) as EventListener)

    stream.addEventListener('reply_chunk', ((event: MessageEvent<string>) => {
      const payload = parseJsonData<ReplyChunkPayload>(event.data)
      if (!payload?.reply_message_id || typeof payload.delta !== 'string') {
        return
      }
      handleReplyChunk(payload)
    }) as EventListener)

    stream.addEventListener('reply_completed', ((event: MessageEvent<string>) => {
      const payload = parseJsonData<ReplyCompletedPayload>(event.data)
      if (!payload?.reply_message_id || typeof payload.content !== 'string') {
        return
      }
      handleReplyCompleted(payload)
    }) as EventListener)

    stream.addEventListener('reply_failed', ((event: MessageEvent<string>) => {
      const payload = parseJsonData<ReplyFailedPayload>(event.data)
      if (!payload?.reply_message_id || !payload.error) {
        return
      }
      handleReplyFailed(payload)
    }) as EventListener)

    stream.addEventListener('evaluation_unavailable', ((event: MessageEvent<string>) => {
      const payload = parseJsonData<EvaluationUnavailablePayload>(event.data)
      if (!payload || typeof payload.message !== 'string') {
        return
      }
      handleEvaluationUnavailable(payload)
    }) as EventListener)

    stream.onerror = () => {
      handleStreamDisconnect()
    }
  }

  function startReplyStream(userMessageId: string, streamUrl: string): void {
    closeStream()
    activeReplyMessageId = null
    activeUserMessageId = userMessageId
    const stream = openReplyStream(streamUrl)
    activeStream = stream
    attachStreamHandlers(stream)
  }

  function beginAutoRestart(userMessageId: string): void {
    const conversationId = activeConversationId.value
    if (!conversationId) {
      return
    }
    // Preserve the failed/pending reply slot so the user still sees context.
    markReplyPendingForUser(userMessageId)
    error.value = null
    isTyping.value = true
    // Auto-restart after history load has no stream_url in payload; use the known route.
    startReplyStream(userMessageId, getReplyStreamPath(conversationId, userMessageId))
  }

  async function loadHistory(conversationId?: string): Promise<void> {
    const targetConversationId = conversationId ?? activeConversationId.value
    if (!targetConversationId) {
      clearTimelineState()
      return
    }

    if (targetConversationId !== activeConversationId.value) {
      activeConversationId.value = targetConversationId
      clearTimelineState()
      // clearTimelineState() keeps activeConversationId intact by design.
      activeConversationId.value = targetConversationId
    }

    error.value = null
    isLoading.value = true
    try {
      const response = await listMessages(targetConversationId)
      // Ignore stale response if the user switched conversation during load.
      if (activeConversationId.value !== targetConversationId) {
        return
      }
      messages.value = (response.messages as ApiChatMessage[]).slice()

      const restartUserMessageId = findAutoRestartUserMessageId()
      if (restartUserMessageId && !isSending.value && !isTyping.value && !isStreaming.value) {
        beginAutoRestart(restartUserMessageId)
      }
    } catch (err) {
      if (activeConversationId.value === targetConversationId) {
        error.value = toUserError(err)
      }
      throw err
    } finally {
      if (activeConversationId.value === targetConversationId) {
        isLoading.value = false
      }
    }
  }

  async function sendMessage(text: string): Promise<void> {
    const content = text.trim()
    if (!content) {
      error.value = EMPTY_MESSAGE_ERROR
      return
    }
    const conversationId = activeConversationId.value
    if (!conversationId) {
      error.value = NO_CONVERSATION_ERROR
      return
    }
    if (isBusy.value) {
      return
    }

    error.value = null
    isSending.value = true

    try {
      const response = await postMessage(conversationId, content)
      const userMessage = response.message as ApiChatMessage
      messages.value.push({
        ...userMessage,
        type: userMessage.type ?? 'message',
      })

      isTyping.value = true
      isSending.value = false
      // Start streaming the character reply for this saved user message.
      // No second user message is created here.
      const streamUrl =
        (response as unknown as StreamUrlCarrier).stream_url ??
        getReplyStreamPath(conversationId, userMessage.id)
      startReplyStream(userMessage.id, streamUrl)
    } catch (err) {
      resetInFlightFlags()
      error.value = toUserError(err)
      throw err
    }
  }

  /**
   * Retry a failed character reply for an existing user message.
   * Reuses the same user message id and never appends a duplicate user message.
   */
  async function retryMessage(userMessageId: string): Promise<void> {
    const conversationId = activeConversationId.value
    if (!userMessageId || isBusy.value) {
      return
    }
    if (!conversationId) {
      error.value = NO_CONVERSATION_ERROR
      return
    }

    error.value = null
    isSending.value = true
    markReplyPendingForUser(userMessageId)

    try {
      const accepted = await retryReply(conversationId, userMessageId)
      lastFailedUserMessageId = null
      isTyping.value = true
      isSending.value = false
      startReplyStream(accepted.message_id || userMessageId, accepted.stream_url)
    } catch (err) {
      resetInFlightFlags()
      error.value = toUserError(err)
      // Keep the original user message and failed reply context visible.
      lastFailedUserMessageId = userMessageId
      throw err
    }
  }

  /** Retry the most recent failed reply, if one exists. */
  async function retryLastFailed(): Promise<void> {
    const userMessageId = findLatestFailedUserMessageId()
    if (!userMessageId) {
      return
    }
    await retryMessage(userMessageId)
  }

  /**
   * Submit thumbs up/down feedback for a character message.
   * Stores per-message selected/pending/error state; does not duplicate messages.
   */
  async function submitFeedback(messageId: string, value: FeedbackValue): Promise<void> {
    const target = messages.value.find((m) => m.id === messageId)
    if (!target || target.role !== 'character' || target.type === 'news_card') {
      return
    }

    const current = ensureFeedbackState(messageId)
    if (current.pending) {
      return
    }

    setFeedbackState(messageId, { pending: true, error: null })

    try {
      const charactersStore = useCharactersStore()
      const characterId = charactersStore.selectedCharacterId
      if (!characterId) {
        setFeedbackState(messageId, {
          pending: false,
          error: 'Выберите персонажа, чтобы оставить оценку.',
        })
        return
      }

      await submitStyleFeedback(characterId, { message_id: messageId, value })
      setFeedbackState(messageId, {
        selected: value,
        pending: false,
        error: null,
      })
    } catch (err) {
      setFeedbackState(messageId, {
        pending: false,
        error: toUserError(err),
      })
      throw err
    }
  }

  function getFeedbackState(messageId: string): FeedbackState {
    return feedbackByMessageId.value[messageId] ?? defaultFeedbackState(messageId)
  }

  return {
    // State
    activeConversationId,
    messages,
    timeline,
    feedbackByMessageId,
    isLoading,
    isTyping,
    isSending,
    isStreaming,
    isBusy,
    isEmpty,
    error,
    errorMessage,
    noticeMessage,

    // Actions
    setActiveConversation,
    loadHistory,
    sendMessage,
    retry: retryMessage,
    retryMessage,
    retryLastFailed,
    submitFeedback,
    getFeedbackState,
    clearError,
    dismissNotice,
    reset,
  }
})
