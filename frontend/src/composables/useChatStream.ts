/**
 * Chat stream composable: history load, send, SSE reply, failure/retry/restart.
 */

import { computed, onUnmounted, ref, type ComputedRef, type Ref } from 'vue'

import {
  listMessages,
  openReplyStream,
  retryReply,
  sendMessage as postMessage,
} from '@/api/chat'
import { ApiError } from '@/api/client'
import type {
  Message,
  ReplyChunkPayload,
  ReplyCompletedPayload,
  ReplyFailedPayload,
  ReplyStartedPayload,
} from '@/types/chat'

const DEFAULT_ERROR = 'Не удалось выполнить запрос. Попробуйте ещё раз.'
const EMPTY_MESSAGE_ERROR = 'Введите непустое сообщение.'
const DISCONNECT_ERROR = 'Соединение прервано. Попробуйте ещё раз.'
const DISCONNECT_CODE = 'stream_disconnected'

/** SSE ``evaluation_unavailable`` payload (non-blocking; chat continues). */
interface EvaluationUnavailablePayload {
  message: string
  reason_code?: string | null
}

export interface UseChatStreamReturn {
  messages: Ref<Message[]>
  isTyping: Ref<boolean>
  isSending: Ref<boolean>
  isStreaming: Ref<boolean>
  /** True while POST or reply stream is in flight (disables ChatInput). */
  isBusy: ComputedRef<boolean>
  /** User-safe error text for banner / retry UX; null when idle. */
  error: Ref<string | null>
  /** Alias of `error` for ChatView / ErrorBanner wiring. */
  errorMessage: ComputedRef<string | null>
  /**
   * Non-blocking informational notice from ``evaluation_unavailable`` SSE.
   * Server Russian ``message`` is shown as-is; null when dismissed / idle.
   */
  noticeMessage: Ref<string | null>
  /** Clear the evaluation-unavailable notice banner. */
  dismissNotice: () => void
  loadHistory: () => Promise<void>
  sendMessage: (text: string) => Promise<void>
  /** Retry a failed reply for the given user message id (no new user message). */
  retry: (userMessageId: string) => Promise<void>
  /** Retry the most recent failed reply attempt, if any. */
  retryLastFailed: () => Promise<void>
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

export function useChatStream(): UseChatStreamReturn {
  const messages = ref<Message[]>([])
  const isTyping = ref(false)
  const isSending = ref(false)
  const isStreaming = ref(false)
  const error = ref<string | null>(null)
  const errorMessage = computed(() => error.value)
  const noticeMessage = ref<string | null>(null)

  const isBusy = computed(
    () => isSending.value || isTyping.value || isStreaming.value,
  )

  function dismissNotice(): void {
    noticeMessage.value = null
  }

  let activeStream: EventSource | null = null
  /** Character reply message id for the active stream (from reply_started). */
  let activeReplyMessageId: string | null = null
  /** User message id whose reply stream is open. */
  let activeUserMessageId: string | null = null
  /** User message id of the latest failed reply (for retryLastFailed). */
  let lastFailedUserMessageId: string | null = null

  function closeStream(): void {
    if (activeStream) {
      activeStream.close()
      activeStream = null
    }
  }

  function findMessageIndex(id: string): number {
    return messages.value.findIndex((m) => m.id === id)
  }

  function replaceMessage(id: string, next: Message): void {
    const idx = findMessageIndex(id)
    if (idx === -1) {
      messages.value.push(next)
      return
    }
    messages.value[idx] = next
  }

  function resetInFlightFlags(): void {
    isTyping.value = false
    isStreaming.value = false
    isSending.value = false
  }

  /** Mark local failed/pending character reply for a user message as empty pending. */
  function markReplyPendingForUser(userMessageId: string): void {
    for (let i = messages.value.length - 1; i >= 0; i -= 1) {
      const current = messages.value[i]
      if (
        current.role === 'character' &&
        current.reply_to_message_id === userMessageId &&
        (current.status === 'failed' || current.status === 'pending')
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
      })
    }
  }

  /**
   * User message id to auto-restart on history load: latest pending character
   * reply, or a trailing user message with no character reply yet.
   */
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
        current.reply_to_message_id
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
      })
      return
    }
    // Prefer updating a prior failed/pending reply for the same user message.
    markReplyPendingForUser(payload.message_id)
    const pendingIdx = messages.value.findIndex(
      (m) =>
        m.role === 'character' &&
        m.reply_to_message_id === payload.message_id &&
        m.status === 'pending',
    )
    if (pendingIdx !== -1) {
      const current = messages.value[pendingIdx]
      if (current.id !== payload.reply_message_id) {
        messages.value[pendingIdx] = {
          ...current,
          id: payload.reply_message_id,
          content: '',
          status: 'pending',
          error: null,
        }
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

  /** Informational only: does not stop streaming or set reply error. */
  function handleEvaluationUnavailable(payload: EvaluationUnavailablePayload): void {
    if (typeof payload.message !== 'string' || !payload.message.trim()) {
      return
    }
    noticeMessage.value = payload.message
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

  function startReplyStream(userMessageId: string): void {
    closeStream()
    activeReplyMessageId = null
    activeUserMessageId = userMessageId
    const stream = openReplyStream(userMessageId)
    activeStream = stream
    attachStreamHandlers(stream)
  }

  function beginAutoRestart(userMessageId: string): void {
    markReplyPendingForUser(userMessageId)
    error.value = null
    isTyping.value = true
    startReplyStream(userMessageId)
  }

  async function loadHistory(): Promise<void> {
    error.value = null
    try {
      const response = await listMessages('')
      messages.value = response.messages.slice()

      const restartUserMessageId = findAutoRestartUserMessageId()
      if (restartUserMessageId && !isBusy.value) {
        beginAutoRestart(restartUserMessageId)
      }
    } catch (err) {
      error.value = toUserError(err)
      throw err
    }
  }

  async function sendMessage(text: string): Promise<void> {
    const content = text.trim()
    if (!content) {
      error.value = EMPTY_MESSAGE_ERROR
      return
    }
    if (isBusy.value) {
      return
    }

    error.value = null
    isSending.value = true

    try {
      const response = await postMessage('', content)
      const userMessage = response.message
      messages.value.push(userMessage)

      isTyping.value = true
      isSending.value = false
      startReplyStream(userMessage.id)
    } catch (err) {
      resetInFlightFlags()
      error.value = toUserError(err)
      throw err
    }
  }

  async function retry(userMessageId: string): Promise<void> {
    if (!userMessageId || isBusy.value) {
      return
    }

    error.value = null
    isSending.value = true
    markReplyPendingForUser(userMessageId)

    try {
      const accepted = await retryReply('', userMessageId)
      lastFailedUserMessageId = null
      isTyping.value = true
      isSending.value = false
      startReplyStream(accepted.message_id || userMessageId)
    } catch (err) {
      resetInFlightFlags()
      error.value = toUserError(err)
      lastFailedUserMessageId = userMessageId
      throw err
    }
  }

  async function retryLastFailed(): Promise<void> {
    const userMessageId = findLatestFailedUserMessageId()
    if (!userMessageId) {
      return
    }
    await retry(userMessageId)
  }

  onUnmounted(() => {
    closeStream()
  })

  return {
    messages,
    isTyping,
    isSending,
    isStreaming,
    isBusy,
    error,
    errorMessage,
    noticeMessage,
    dismissNotice,
    loadHistory,
    sendMessage,
    retry,
    retryLastFailed,
  }
}
