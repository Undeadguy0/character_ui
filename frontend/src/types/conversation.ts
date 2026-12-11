/**
 * Conversation API types mirroring specs/008 contracts/conversations-chat-api.md.
 * Field names use API snake_case for fidelity with JSON payloads.
 */

export interface Conversation {
  id: string
  character_id: string
  title: string | null
  created_at: string
  updated_at: string
}

export interface ConversationListResponse {
  items: Conversation[]
}

export interface ConversationResponse {
  conversation: Conversation
}

export interface ConversationCreateRequest {
  title?: string | null
}

export interface ConversationUpdateRequest {
  title?: string | null
}
