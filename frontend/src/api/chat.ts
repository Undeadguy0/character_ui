/**
 * Chat API client: message list/send, reply SSE URL/EventSource, retry stub.
 * Paths match contracts/chat-api.yaml.
 */

import { apiGet, apiPost, apiUrl } from './client'
import type {
  CreateMessageRequest,
  MessageListResponse,
  MessageResponse,
  RetryAcceptedResponse,
} from '@/types/chat'

const MESSAGES_PATH = '/api/chat/messages'

function messagePath(messageId: string): string {
  return `${MESSAGES_PATH}/${encodeURIComponent(messageId)}`
}

/** GET /api/chat/messages — conversation history in chronological order. */
export function listMessages(): Promise<MessageListResponse> {
  return apiGet<MessageListResponse>(MESSAGES_PATH)
}

/** POST /api/chat/messages — persist user message before reply generation. */
export function sendMessage(content: string): Promise<MessageResponse> {
  const body: CreateMessageRequest = { content }
  return apiPost<MessageResponse>(MESSAGES_PATH, body)
}

/** Relative path for the reply SSE endpoint of a user message. */
export function getReplyStreamPath(messageId: string): string {
  return `${messagePath(messageId)}/reply/stream`
}

/**
 * Absolute (or same-origin) URL for EventSource connection to the reply stream.
 * GET /api/chat/messages/{messageId}/reply/stream
 */
export function getReplyStreamUrl(messageId: string): string {
  return apiUrl(getReplyStreamPath(messageId))
}

/** Open an EventSource for the character reply stream of a user message. */
export function openReplyStream(messageId: string): EventSource {
  return new EventSource(getReplyStreamUrl(messageId))
}

/**
 * POST /api/chat/messages/{messageId}/retry — accept retry for a failed reply.
 * Stub export for US2; reconnect via getReplyStreamUrl / openReplyStream after.
 */
export function retryReply(messageId: string): Promise<RetryAcceptedResponse> {
  return apiPost<RetryAcceptedResponse>(`${messagePath(messageId)}/retry`)
}
