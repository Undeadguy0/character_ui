/**
 * Chat API types mirroring contracts/chat-api.yaml.
 * Field names use API snake_case for fidelity with JSON payloads.
 */

export type MessageRole = 'user' | 'character'

export type MessageStatus = 'completed' | 'pending' | 'failed'

export interface ErrorObject {
  code: string
  /** User-safe message (Russian in API responses). */
  message: string
}

export interface Message {
  id: string
  role: MessageRole
  content: string
  status: MessageStatus
  reply_to_message_id?: string | null
  error?: ErrorObject | null
  created_at: string
}

export interface CreateMessageRequest {
  content: string
}

export interface MessageResponse {
  message: Message
}

export interface MessageListResponse {
  messages: Message[]
}

export interface RetryAcceptedResponse {
  message_id: string
  status: 'pending'
  stream_url: string
}

export interface ErrorResponse {
  error: ErrorObject
}

/** SSE event names for character reply streaming. */
export type StreamEventType =
  | 'reply_started'
  | 'reply_chunk'
  | 'reply_completed'
  | 'reply_failed'

export interface ReplyStartedPayload {
  message_id: string
  reply_message_id: string
}

export interface ReplyChunkPayload {
  message_id: string
  reply_message_id: string
  delta: string
}

export interface ReplyCompletedPayload {
  message_id: string
  reply_message_id: string
  content: string
}

export interface ReplyFailedPayload {
  message_id: string
  reply_message_id: string
  error: ErrorObject
}

export type StreamEventPayload =
  | ReplyStartedPayload
  | ReplyChunkPayload
  | ReplyCompletedPayload
  | ReplyFailedPayload

export interface ReplyStartedEvent {
  event: 'reply_started'
  data: ReplyStartedPayload
}

export interface ReplyChunkEvent {
  event: 'reply_chunk'
  data: ReplyChunkPayload
}

export interface ReplyCompletedEvent {
  event: 'reply_completed'
  data: ReplyCompletedPayload
}

export interface ReplyFailedEvent {
  event: 'reply_failed'
  data: ReplyFailedPayload
}

export type StreamEvent =
  | ReplyStartedEvent
  | ReplyChunkEvent
  | ReplyCompletedEvent
  | ReplyFailedEvent
