/**
 * Chat stream composable: history load, send, SSE reply progressive update.
 * Happy-path states for US1 (typing / streaming / completed).
 */

import { computed, onUnmounted, ref, type ComputedRef, type Ref } from 'vue'

import { listMessages, openReplyStream, sendMessage as postMessage } from '@/api/chat'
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

export interface UseChatStreamReturn {
  messages: Ref<Message[]>
  isTyping: Ref<boolean>
  isSending: Ref<boolean>
  isStreaming: Ref<boolean>
  /** True while POST or reply stream is in flight (disables ChatInput). */
  isBusy: ComputedRef<boolean>
  error: Ref<string | null>
  loadHistory: () => Promise<void>
  sendMessage: (text: string) => Promise<void>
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

  const isBusy = computed(
    () => isSending.value || isTyping.value || isStreaming.value,
  )

  let activeStream: EventSource | null = null
  /** Character reply message id for the active stream (from reply_started). */
  let activeReplyMessageId: string | null = null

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

  function handleReplyStarted(payload: ReplyStartedPayload): void {
    activeReplyMessageId = payload.reply_message_id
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
    activeReplyMessageId = null
    closeStream()
    resetInFlightFlags()
  }

  /** Minimal failure stop so US1 does not hang; full retry UX is T048. */
  function handleReplyFailed(payload: ReplyFailedPayload): void {
    const idx = findMessageIndex(payload.reply_message_id)
    if (idx !== -1) {
      const current = messages.value[idx]
      replaceMessage(payload.reply_message_id, {
        ...current,
        content: '',
        status: 'failed',
        error: payload.error,
      })
    } else {
      messages.value.push({
        id: payload.reply_message_id,
        role: 'character',
        content: '',
        status: 'failed',
        reply_to_message_id: payload.message_id,
        error: payload.error,
        created_at: new Date().toISOString(),
      })
    }
    error.value = payload.error.message
    activeReplyMessageId = null
    closeStream()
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

    stream.onerror = () => {
      // Disconnect before terminal event: stop typing; leave partial for T048 discard rules.
      if (!activeStream) {
        return
      }
      closeStream()
      if (activeReplyMessageId) {
        const idx = findMessageIndex(activeReplyMessageId)
        if (idx !== -1 && messages.value[idx].status === 'pending') {
          const current = messages.value[idx]
          replaceMessage(activeReplyMessageId, {
            ...current,
            content: '',
            status: 'failed',
            error: {
              code: 'stream_disconnected',
              message: 'Соединение прервано. Попробуйте ещё раз.',
            },
          })
        }
      }
      if (!error.value) {
        error.value = 'Соединение прервано. Попробуйте ещё раз.'
      }
      activeReplyMessageId = null
      resetInFlightFlags()
    }
  }

  function startReplyStream(userMessageId: string): void {
    closeStream()
    activeReplyMessageId = null
    const stream = openReplyStream(userMessageId)
    activeStream = stream
    attachStreamHandlers(stream)
  }

  async function loadHistory(): Promise<void> {
    error.value = null
    try {
      const response = await listMessages()
      messages.value = response.messages.slice()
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
      const response = await postMessage(content)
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
    loadHistory,
    sendMessage,
  }
}
