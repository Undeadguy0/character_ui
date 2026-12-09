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

type ControllableEventSource = EventSource & {
  emit: (type: string, data: string) => void
}

/** Minimal EventSource stub that never auto-errors; supports manual emit. */
function createSilentEventSource(): ControllableEventSource {
  const listeners = new Map<string, Set<EventListener>>()
  const source = {
    close: vi.fn(),
    addEventListener: vi.fn((type: string, listener: EventListener) => {
      const set = listeners.get(type) ?? new Set()
      set.add(listener)
      listeners.set(type, set)
    }),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(() => true),
    emit(type: string, data: string) {
      const set = listeners.get(type)
      if (!set) {
        return
      }
      const event = { data } as MessageEvent<string>
      for (const listener of set) {
        listener(event as Event)
      }
    },
    onerror: null,
    onmessage: null,
    onopen: null,
    readyState: 1,
    url: '',
    withCredentials: false,
    CONNECTING: 0,
    OPEN: 1,
    CLOSED: 2,
  }
  return source as unknown as ControllableEventSource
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

describe('useChatStream evaluation_unavailable', () => {
  let scope: ReturnType<typeof effectScope>
  let stream: ControllableEventSource

  beforeEach(() => {
    listMessagesMock.mockReset()
    sendMessageMock.mockReset()
    openReplyStreamMock.mockReset()
    retryReplyMock.mockReset()
    stream = createSilentEventSource()
    openReplyStreamMock.mockImplementation(() => stream)
    scope = effectScope()
  })

  afterEach(() => {
    scope.stop()
  })

  it('exposes server message as non-blocking notice without stopping stream', async () => {
    listMessagesMock.mockResolvedValue({ messages: [] })
    const user = makeMessage({
      id: 'u-eval',
      role: 'user',
      content: 'Привет',
      created_at: '2026-01-01T12:00:00.000Z',
    })
    sendMessageMock.mockResolvedValue({ message: user })

    const chat = scope.run(() => useChatStream())!
    await chat.loadHistory()
    await chat.sendMessage('Привет')

    expect(chat.noticeMessage.value).toBeNull()
    expect(chat.isTyping.value).toBe(true)

    const noticeText =
      'Эмоциональная оценка сейчас недоступна. Ответ персонажа продолжается.'
    stream.emit(
      'evaluation_unavailable',
      JSON.stringify({ message: noticeText, reason_code: 'timeout' }),
    )

    expect(chat.noticeMessage.value).toBe(noticeText)
    expect(chat.error.value).toBeNull()
    expect(chat.isTyping.value).toBe(true)
    expect(stream.close).not.toHaveBeenCalled()

    stream.emit(
      'reply_started',
      JSON.stringify({ message_id: 'u-eval', reply_message_id: 'c-eval' }),
    )
    stream.emit(
      'reply_chunk',
      JSON.stringify({
        message_id: 'u-eval',
        reply_message_id: 'c-eval',
        delta: 'Здравствуй',
      }),
    )

    expect(chat.noticeMessage.value).toBe(noticeText)
    expect(chat.messages.value.some((m) => m.id === 'c-eval')).toBe(true)
    expect(chat.isStreaming.value).toBe(true)
  })

  it('dismissNotice clears the banner text', async () => {
    listMessagesMock.mockResolvedValue({ messages: [] })
    const user = makeMessage({
      id: 'u-dismiss',
      role: 'user',
      content: 'Тест',
      created_at: '2026-01-01T12:00:00.000Z',
    })
    sendMessageMock.mockResolvedValue({ message: user })

    const chat = scope.run(() => useChatStream())!
    await chat.sendMessage('Тест')

    stream.emit(
      'evaluation_unavailable',
      JSON.stringify({ message: 'Оценка недоступна' }),
    )
    expect(chat.noticeMessage.value).toBe('Оценка недоступна')

    chat.dismissNotice()
    expect(chat.noticeMessage.value).toBeNull()
  })
})
