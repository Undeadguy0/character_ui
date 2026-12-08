/**
 * useChatStream history bootstrap tests (US3 / T052).
 */

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Message } from '@/types/chat'

const {
  listMessagesMock,
  sendMessageMock,
  openReplyStreamMock,
  retryReplyMock,
} = vi.hoisted(() => ({
  listMessagesMock: vi.fn(),
  sendMessageMock: vi.fn(),
  openReplyStreamMock: vi.fn(),
  retryReplyMock: vi.fn(),
}))

vi.mock('@/api/chat', () => ({
  listMessages: listMessagesMock,
  sendMessage: sendMessageMock,
  openReplyStream: openReplyStreamMock,
  retryReply: retryReplyMock,
}))

// Composable registers onUnmounted; stub it outside a component setup.
vi.mock('vue', async (importOriginal) => {
  const vue = await importOriginal<typeof import('vue')>()
  return {
    ...vue,
    onUnmounted: vi.fn(),
  }
})

import { effectScope } from 'vue'

import { useChatStream } from './useChatStream'

function makeMessage(partial: Partial<Message> & Pick<Message, 'id' | 'role' | 'content'>): Message {
  return {
    status: 'completed',
    reply_to_message_id: null,
    error: null,
    created_at: '2026-01-01T00:00:00.000Z',
    ...partial,
  }
}

/** Minimal EventSource stub that never auto-errors. */
function createSilentEventSource(): EventSource {
  const listeners = new Map<string, Set<EventListener>>()
  return {
    close: vi.fn(),
    addEventListener: vi.fn((type: string, listener: EventListener) => {
      const set = listeners.get(type) ?? new Set()
      set.add(listener)
      listeners.set(type, set)
    }),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(() => true),
    onerror: null,
    onmessage: null,
    onopen: null,
    readyState: 1,
    url: '',
    withCredentials: false,
    CONNECTING: 0,
    OPEN: 1,
    CLOSED: 2,
  } as unknown as EventSource
}

describe('useChatStream history', () => {
  let scope: ReturnType<typeof effectScope>

  beforeEach(() => {
    listMessagesMock.mockReset()
    sendMessageMock.mockReset()
    openReplyStreamMock.mockReset()
    retryReplyMock.mockReset()
    openReplyStreamMock.mockImplementation(() => createSilentEventSource())
    scope = effectScope()
  })

  afterEach(() => {
    scope.stop()
  })

  it('loads existing history in chronological order', async () => {
    const history: Message[] = [
      makeMessage({
        id: 'u1',
        role: 'user',
        content: 'Первое',
        created_at: '2026-01-01T10:00:00.000Z',
      }),
      makeMessage({
        id: 'c1',
        role: 'character',
        content: 'Ответ один',
        reply_to_message_id: 'u1',
        created_at: '2026-01-01T10:00:01.000Z',
      }),
      makeMessage({
        id: 'u2',
        role: 'user',
        content: 'Второе',
        created_at: '2026-01-01T10:01:00.000Z',
      }),
      makeMessage({
        id: 'c2',
        role: 'character',
        content: 'Ответ два',
        reply_to_message_id: 'u2',
        created_at: '2026-01-01T10:01:01.000Z',
      }),
    ]
    listMessagesMock.mockResolvedValue({ messages: history })

    const chat = scope.run(() => useChatStream())!
    await chat.loadHistory()

    expect(listMessagesMock).toHaveBeenCalledTimes(1)
    expect(chat.messages.value.map((m) => m.id)).toEqual(['u1', 'c1', 'u2', 'c2'])
    expect(chat.messages.value.map((m) => m.content)).toEqual([
      'Первое',
      'Ответ один',
      'Второе',
      'Ответ два',
    ])
    expect(chat.error.value).toBeNull()
    expect(openReplyStreamMock).not.toHaveBeenCalled()
  })

  it('empty history has no error', async () => {
    listMessagesMock.mockResolvedValue({ messages: [] })

    const chat = scope.run(() => useChatStream())!
    await chat.loadHistory()

    expect(chat.messages.value).toEqual([])
    expect(chat.error.value).toBeNull()
    expect(chat.errorMessage.value).toBeNull()
    expect(openReplyStreamMock).not.toHaveBeenCalled()
  })

  it('appends a new user message after history load', async () => {
    const history: Message[] = [
      makeMessage({
        id: 'u1',
        role: 'user',
        content: 'Старое',
        created_at: '2026-01-01T10:00:00.000Z',
      }),
      makeMessage({
        id: 'c1',
        role: 'character',
        content: 'Старый ответ',
        reply_to_message_id: 'u1',
        created_at: '2026-01-01T10:00:01.000Z',
      }),
    ]
    listMessagesMock.mockResolvedValue({ messages: history })

    const newUser = makeMessage({
      id: 'u-new',
      role: 'user',
      content: 'Новое сообщение',
      created_at: '2026-01-01T11:00:00.000Z',
    })
    sendMessageMock.mockResolvedValue({ message: newUser })

    const chat = scope.run(() => useChatStream())!
    await chat.loadHistory()
    expect(chat.messages.value).toHaveLength(2)

    await chat.sendMessage('Новое сообщение')

    expect(sendMessageMock).toHaveBeenCalledWith('Новое сообщение')
    expect(chat.messages.value.map((m) => m.id)).toEqual(['u1', 'c1', 'u-new'])
    expect(chat.messages.value[2]?.content).toBe('Новое сообщение')
    expect(openReplyStreamMock).toHaveBeenCalledWith('u-new')
    expect(chat.error.value).toBeNull()
  })
})
