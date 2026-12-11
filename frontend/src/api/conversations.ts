/**
 * Conversations API client.
 * Paths match specs/008 contracts/conversations-chat-api.md.
 */

import { apiGet, apiPost, apiRequest } from './client'
import type {
  ConversationCreateRequest,
  ConversationListResponse,
  ConversationResponse,
  ConversationUpdateRequest,
} from '@/types/conversation'

function characterConversationsPath(characterId: string): string {
  return `/api/characters/${encodeURIComponent(characterId)}/conversations`
}

function conversationPath(conversationId: string): string {
  return `/api/conversations/${encodeURIComponent(conversationId)}`
}

/** GET /api/characters/{character_id}/conversations - list chats for a character. */
export function listConversations(characterId: string): Promise<ConversationListResponse> {
  return apiGet<ConversationListResponse>(characterConversationsPath(characterId))
}

/** POST /api/characters/{character_id}/conversations - create a chat for a character. */
export function createConversation(
  characterId: string,
  payload: ConversationCreateRequest = {},
): Promise<ConversationResponse> {
  return apiPost<ConversationResponse>(characterConversationsPath(characterId), payload)
}

/** PATCH /api/conversations/{conversation_id} - update a conversation. */
export function updateConversation(
  conversationId: string,
  payload: ConversationUpdateRequest,
): Promise<ConversationResponse> {
  return apiRequest<ConversationResponse>(conversationPath(conversationId), {
    method: 'PATCH',
    body: payload,
  })
}

/** DELETE /api/conversations/{conversation_id} - delete a conversation and its messages. */
export function deleteConversation(conversationId: string): Promise<void> {
  return apiRequest<void>(conversationPath(conversationId), {
    method: 'DELETE',
    emptyResponse: true,
  })
}
