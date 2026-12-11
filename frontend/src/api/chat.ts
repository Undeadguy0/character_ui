/**
 * Chat API client: conversation-scoped message list/send, reply SSE, retry.
 * Paths match specs/008 conversations-chat-api.md and 009 frontend contract.
 */

import { apiGet, apiPost, apiUrl } from './client'
import type {
  CreateMessageRequest,
  MessageListResponse,
  MessageResponse,
  RetryAcceptedResponse,
} from '@/types/chat'

function conversationMessagesPath(conversationId: string): string {
  return `/api/conversations/${encodeURIComponent(conversationId)}/messages`
}

function conversationMessagePath(conversationId: string, messageId: string): string {
  return `${conversationMessagesPath(conversationId)}/${encodeURIComponent(messageId)}`
}

/** GET /api/conversations/{conversation_id}/messages — conversation history in chronological order. */
export function listMessages(conversationId: string): Promise<MessageListResponse> {
  return apiGet<MessageListResponse>(conversationMessagesPath(conversationId))
}

/** POST /api/conversations/{conversation_id}/messages — persist user message before reply generation. */
export function sendMessage(conversationId: string, content: string): Promise<MessageResponse> {
  const body: CreateMessageRequest = { content }
  return apiPost<MessageResponse>(conversationMessagesPath(conversationId), body)
}

/** Relative path for the reply SSE endpoint of a user message in a conversation. */
export function getReplyStreamPath(conversationId: string, messageId: string): string {
  return `${conversationMessagePath(conversationId, messageId)}/reply/stream`
}

/**
 * Resolve a reply stream URL/path from an API response to an EventSource URL.
 * Accepts the `stream_url` returned by create-message/retry responses or a relative path.
 */
export function getReplyStreamUrl(streamUrl: string): string {
  return apiUrl(streamUrl)
}

/** Open an EventSource for a character reply stream using a stream URL/path from the API. */
export function openReplyStream(streamUrl: string): EventSource {
  return new EventSource(getReplyStreamUrl(streamUrl))
}

/**
 * POST /api/conversations/{conversation_id}/messages/{messageId}/retry — accept retry for a failed reply.
 * Reconnect via openReplyStream(response.stream_url) after.
 */
export function retryReply(
  conversationId: string,
  messageId: string,
): Promise<RetryAcceptedResponse> {
  return apiPost<RetryAcceptedResponse>(`${conversationMessagePath(conversationId, messageId)}/retry`)
}
