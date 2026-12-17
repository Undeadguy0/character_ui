/**
 * ChatView timeline rendering tests (US1 / T020).
 *
 * Covers: user/character/news_card rendering, typing indicator, error+Retry,
 * no duplicate user message after retry, feedback selected state.
 *
 * ChatView wraps ChatPanel, which reads state from Pinia stores (characters/chat).
 * Tests mount with a real Pinia, seed character+conversation selection, mock API
 * boundaries used by the stores/panel, and assert on visible UI.
 */

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

import type { Message } from '@/types/chat'
import { useCharactersStore } from '@/stores/characters'
import { useChatStore } from '@/stores/chat'

const {
  listMessagesMock,
  sendMessageMock,
  retryReplyMock,
  openReplyStreamMock,
  getReplyStreamPathMock,
  listConversationsMock,
  createConversationMock,
  deleteConversationMock,
  submitStyleFeedbackMock,
} = vi.hoisted(() => ({
  listMessagesMock: vi.fn(),
  sendMessageMock: vi.fn(),
  retryReplyMock: vi.fn(),
  openReplyStreamMock: vi.fn(),
  getReplyStreamPathMock: vi.fn(
    (conversationId: string, messageId: string) =>
      `/api/conversations/${conversationId}/messages/${messageId}/reply/stream`,
  ),
  listConversationsMock: vi.fn(),
  createConversationMock: vi.fn(),
  deleteConversationMock: vi.fn(),
  submitStyleFeedbackMock: vi.fn(),
}))

vi.mock('@/api/chat', () => ({
  listMessages: listMessagesMock,
  sendMessage: sendMessageMock,
  retryReply: retryReplyMock,
  openReplyStream: openReplyStreamMock,
  getReplyStreamPath: getReplyStreamPathMock,
}))

vi.mock('@/api/conversations', () => ({
  listConversations: listConversationsMock,
  createConversation: createConversationMock,
  deleteConversation: deleteConversationMock,
}))

vi.mock('@/api/style', () => ({
  submitStyleFeedback: submitStyleFeedbackMock,
}))

import ChatView from './ChatView.vue'

const CHARACTER = {
  id: 'char-1',
  name: 'Мира',
  status: 'active',
  created_at: '2026-01-01T00:00:00.000Z',
  updated_at: '2026-01-01T00:00:00.000Z',
}

const CONVERSATION = {
  id: 'conv-1',
  character_id: 'char-1',
  title: null,
  created_at: '2026-01-01T00:00:00.000Z',
  updated_at: '2026-01-01T00:00:00.000Z',
}

function makeMessage(
  partial: Partial<Message> & Pick<Message, 'id' | 'role' | 'content'>,
): Message {
  return {
    status: 'completed',
    reply_to_message_id: null,
    error: null,
    created_at: '2026-01-01T10:00:00.000Z',
    ...partial,
  }
}

/** Planned news-card timeline item (T009/T022/T023). */
function makeNewsCardMessage() {
  return {
    id: 'news-1',
    type: 'news_card',
    role: 'character',
    status: 'completed',
    content: 'В Калининграде открыли новую набережную после ремонта.',
    title: 'Новая набережная в Калининграде',
    summary: 'В Калининграде открыли новую набережную после ремонта.',
    source_name: 'Калининград.Ru',
    original_url: 'https://example.com/news/kaliningrad-embankment',
    is_fiction: false,
    reply_to_message_id: null,
    error: null,
    created_at: '2026-01-01T10:05:00.000Z',
  } as unknown as Message
}

/** Fictional story item (T026): must be visually distinct from real news. */
function makeFictionStoryMessage() {
  return {
    id: 'story-1',
    type: 'story',
    role: 'character',
    status: 'completed',
    content: 'Однажды я гуляла по набережной и встретила говорящего кота.',
    title: 'Встреча на набережной',
    summary: 'Однажды я гуляла по набережной и встретила говорящего кота.',
    is_fiction: true,
    source_name: null,
    original_url: null,
    reply_to_message_id: null,
    error: null,
    created_at: '2026-01-01T10:06:00.000Z',
  } as unknown as Message
}

interface MountOptions {
  messages?: Message[]
  isTyping?: boolean
  error?: string | null
  notice?: string | null
  feedbackByMessageId?: Record<
    string,
    { message_id: string; selected: 'up' | 'down' | null; pending: boolean; error: string | null }
  >
}

async function mountView(options: MountOptions = {}): Promise<VueWrapper> {
  // ChatPanel watcher loads conversations/history on mount; provide stable responses.
  listConversationsMock.mockResolvedValue({ items: [CONVERSATION] })
  listMessagesMock.mockResolvedValue({ messages: options.messages ?? [] })

  const pinia = createPinia()
  setActivePinia(pinia)

  const charactersStore = useCharactersStore()
  charactersStore.characters = [CHARACTER as any]
  charactersStore.selectedCharacterId = CHARACTER.id
  charactersStore.conversations = [CONVERSATION as any]
  charactersStore.selectedConversationId = CONVERSATION.id

  const chatStore = useChatStore()
  // Pre-seed active conversation so selection checks are consistent before watchers settle.
  chatStore.activeConversationId = CONVERSATION.id

  const wrapper = mount(ChatView, {
    global: {
      plugins: [pinia],
    },
  })

  await flushPromises()
  await flushPromises()

  // Watchers reset/load chat state; apply UI-state overrides after mount settles.
  if (options.messages !== undefined) {
    chatStore.messages = options.messages as any
  }
  if (options.isTyping !== undefined) {
    chatStore.isTyping = options.isTyping
  }
  if (options.error !== undefined) {
    chatStore.error = options.error
  }
  if (options.notice !== undefined) {
    chatStore.noticeMessage = options.notice
  }
  if (options.feedbackByMessageId) {
    chatStore.feedbackByMessageId = { ...options.feedbackByMessageId } as any
  }

  await wrapper.vm.$nextTick()
  return wrapper
}

function findButtonByText(wrapper: VueWrapper, pattern: RegExp): HTMLButtonElement | undefined {
  return wrapper.findAll('button').find((btn) => pattern.test(btn.text()))
    ?.element as HTMLButtonElement | undefined
}

describe('ChatView', () => {
  beforeEach(() => {
    listMessagesMock.mockReset().mockResolvedValue({ messages: [] })
    sendMessageMock.mockReset()
    retryReplyMock.mockReset().mockResolvedValue({
      message_id: 'u1',
      stream_url: '/api/conversations/conv-1/messages/u1/reply/stream',
    })
    openReplyStreamMock.mockReset()
    getReplyStreamPathMock.mockClear()
    listConversationsMock.mockReset().mockResolvedValue({ items: [CONVERSATION] })
    createConversationMock.mockReset()
    deleteConversationMock.mockReset()
    submitStyleFeedbackMock.mockReset()
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('renders user and character messages in the timeline', async () => {
    const wrapper = await mountView({
      messages: [
        makeMessage({ id: 'u1', role: 'user', content: 'Привет, как дела?' }),
        makeMessage({
          id: 'c1',
          role: 'character',
          content: 'Привет! У меня всё спокойно.',
          reply_to_message_id: 'u1',
        }),
      ],
    })

    expect(wrapper.text()).toContain('Привет, как дела?')
    expect(wrapper.text()).toContain('Привет! У меня всё спокойно.')

    const userBubble = wrapper.findAll('[aria-label]').find((n) =>
      n.attributes('aria-label')?.includes('Сообщение Вы'),
    )
    const characterBubble = wrapper.findAll('[aria-label]').find((n) =>
      n.attributes('aria-label')?.includes('Сообщение Мира'),
    )
    expect(userBubble?.exists()).toBe(true)
    expect(characterBubble?.exists()).toBe(true)
  })

  it('renders a real news card as a distinct timeline item with source link', async () => {
    const wrapper = await mountView({
      messages: [
        makeMessage({ id: 'u1', role: 'user', content: 'Что нового в городе?' }),
        makeNewsCardMessage(),
      ],
    })

    const text = wrapper.text()

    expect(text).toContain('Что нового в городе?')
    expect(text).toContain('Новая набережная в Калининграде')
    expect(text).toContain('Калининград.Ru')

    const sourceLink = wrapper
      .findAll('a')
      .find((a) => a.attributes('href') === 'https://example.com/news/kaliningrad-embankment')
    expect(sourceLink, 'news card should render original source link').toBeTruthy()
    // Real news card must not be labeled as fiction.
    expect(text).not.toContain('Вымысел')
  })

  it('renders a fictional story as distinct from a real news card', async () => {
    const wrapper = await mountView({
      messages: [
        makeNewsCardMessage(),
        makeFictionStoryMessage(),
      ],
    })

    const news = wrapper.find('[data-message-kind="news_card"]')
    const story = wrapper.find('[data-message-kind="story"]')

    expect(news.exists(), 'real news card should be rendered').toBe(true)
    expect(story.exists(), 'fiction story item should be rendered').toBe(true)

    // Real news card keeps source metadata and original link.
    expect(news.text()).toContain('Новая набережная в Калининграде')
    expect(news.text()).toContain('Калининград.Ru')
    expect(news.attributes('data-fiction')).toBe('false')
    const newsLink = news.find('a[href="https://example.com/news/kaliningrad-embankment"]')
    expect(newsLink.exists(), 'real news card should expose original source link').toBe(true)

    // Fiction story is explicitly labeled and has no real-source link/styling.
    expect(story.text()).toContain('Вымысел')
    expect(story.text()).toContain('Встреча на набережной')
    expect(story.attributes('data-fiction')).toBe('true')
    expect(story.findAll('a')).toHaveLength(0)
    expect(story.text()).not.toContain('Оригинал')
    expect(story.text()).not.toContain('Калининград.Ru')
  })

  it('shows typing indicator while character reply is pending', async () => {
    const wrapper = await mountView({
      messages: [
        makeMessage({ id: 'u1', role: 'user', content: 'Расскажи что-нибудь' }),
      ],
      isTyping: true,
    })

    const status = wrapper.find('[role="status"]')
    expect(status.exists()).toBe(true)
    expect(wrapper.text()).toContain('печатает')
  })

  it('shows error and Retry action when reply fails', async () => {
    const wrapper = await mountView({
      messages: [
        makeMessage({ id: 'u1', role: 'user', content: 'Привет' }),
        makeMessage({
          id: 'c1',
          role: 'character',
          content: '',
          status: 'failed',
          reply_to_message_id: 'u1',
          error: { code: 'llm_timeout', message: 'Не удалось получить ответ' },
        }),
      ],
      error: 'Не удалось получить ответ. Попробуйте ещё раз.',
    })

    expect(wrapper.text()).toContain('Не удалось получить ответ')
    const retryButton = findButtonByText(wrapper, /Повторить/i)
    expect(retryButton, 'Retry button should be visible on failure').toBeTruthy()
  })

  it('retries without duplicating the original user message', async () => {
    const wrapper = await mountView({
      messages: [
        makeMessage({ id: 'u1', role: 'user', content: 'Скажи привет' }),
        makeMessage({
          id: 'c1',
          role: 'character',
          content: '',
          status: 'failed',
          reply_to_message_id: 'u1',
          error: { code: 'llm_error', message: 'Ошибка генерации' },
        }),
      ],
      error: 'Ошибка генерации',
    })

    const chatStore = useChatStore()
    const retryLastFailedSpy = vi.spyOn(chatStore, 'retryLastFailed').mockResolvedValue(undefined)

    const userMessagesBefore = wrapper.findAll('[aria-label]').filter((n) =>
      n.attributes('aria-label')?.includes('Сообщение Вы'),
    )
    expect(userMessagesBefore).toHaveLength(1)

    const retryButton = findButtonByText(wrapper, /Повторить/i)
    expect(retryButton).toBeTruthy()
    retryButton!.click()
    await flushPromises()

    expect(retryLastFailedSpy).toHaveBeenCalledTimes(1)

    // Simulate post-retry state: same user message remains, reply is pending again.
    chatStore.messages = [
      makeMessage({ id: 'u1', role: 'user', content: 'Скажи привет' }),
      makeMessage({
        id: 'c1',
        role: 'character',
        content: '',
        status: 'pending',
        reply_to_message_id: 'u1',
      }),
    ] as any
    chatStore.error = null
    await wrapper.vm.$nextTick()

    const userMessagesAfter = wrapper.findAll('[aria-label]').filter((n) =>
      n.attributes('aria-label')?.includes('Сообщение Вы'),
    )
    expect(userMessagesAfter).toHaveLength(1)
    expect(wrapper.text()).toContain('Скажи привет')
  })

  it('shows feedback controls and reflects selected feedback state for a character reply', async () => {
    const wrapper = await mountView({
      messages: [
        makeMessage({ id: 'u1', role: 'user', content: 'Как настроение?' }),
        makeMessage({
          id: 'c1',
          role: 'character',
          content: 'Спокойное, спасибо что спросил.',
          reply_to_message_id: 'u1',
        }),
      ],
      feedbackByMessageId: {
        c1: {
          message_id: 'c1',
          selected: 'up',
          pending: false,
          error: null,
        },
      },
    })

    const upButton = wrapper.findAll('button').find((btn) => {
      const label = (btn.attributes('aria-label') ?? '') + ' ' + btn.text()
      return /👍|нрав|полез/i.test(label) && !/не\s*нрав|неполез|👎/i.test(label)
    })
    const downButton = wrapper.findAll('button').find((btn) => {
      const label = (btn.attributes('aria-label') ?? '') + ' ' + btn.text()
      return /👎|не\s*нрав|неполез/i.test(label)
    })

    expect(upButton, 'positive feedback button should be rendered').toBeTruthy()
    expect(downButton, 'negative feedback button should be rendered').toBeTruthy()

    // Selected state should be visible (aria-pressed or selected class/attribute).
    const upEl = upButton!.element as HTMLButtonElement
    const isSelected =
      upEl.getAttribute('aria-pressed') === 'true' ||
      upEl.getAttribute('data-selected') === 'true' ||
      upEl.className.includes('selected') ||
      upEl.className.includes('active')
    expect(isSelected, 'selected positive feedback should be visually/semantically marked').toBe(true)
  })
  it('does not show the redundant multi-chat hint next to the picker', async () => {
    const wrapper = await mountView()

    expect(wrapper.text()).not.toContain('У персонажа может быть несколько чатов')
  })

  it('renders a delete-chat button next to the new-chat button', async () => {
    const wrapper = await mountView()

    const newChat = findButtonByText(wrapper, /Новый чат/)
    const deleteChat = findButtonByText(wrapper, /Удалить чат/)
    expect(newChat).toBeTruthy()
    expect(deleteChat).toBeTruthy()
    // Enabled because a conversation is selected in this fixture.
    expect(deleteChat!.disabled).toBe(false)
  })

  it('disables the delete-chat button when no conversation is selected', async () => {
    listConversationsMock.mockResolvedValue({ items: [] })

    const pinia = createPinia()
    setActivePinia(pinia)
    const charactersStore = useCharactersStore()
    charactersStore.characters = [CHARACTER as any]
    charactersStore.selectedCharacterId = CHARACTER.id
    charactersStore.conversations = []
    charactersStore.selectedConversationId = null

    const wrapper = mount(ChatView, { global: { plugins: [pinia] } })
    await flushPromises()
    await flushPromises()

    const deleteChat = findButtonByText(wrapper, /Удалить чат/)
    // The picker is still shown for a character, but deletion is unavailable.
    expect(deleteChat?.disabled).toBe(true)
  })

  it('deletes the selected conversation after confirmation and selects the next one', async () => {
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)
    deleteConversationMock.mockResolvedValue(undefined)

    const second = { ...CONVERSATION, id: 'conv-2' }
    listConversationsMock.mockResolvedValue({ items: [CONVERSATION, second] })

    const wrapper = await mountView()
    // After deletion the panel reloads conversations; the first remaining one is picked.
    listConversationsMock.mockResolvedValue({ items: [second] })

    const deleteChat = findButtonByText(wrapper, /Удалить чат/)
    expect(deleteChat).toBeTruthy()

    deleteChat!.click()
    await flushPromises()
    await flushPromises()

    expect(confirmSpy).toHaveBeenCalledTimes(1)
    expect(deleteConversationMock).toHaveBeenCalledWith('conv-1')
    expect(useCharactersStore().selectedConversationId).toBe('conv-2')

    confirmSpy.mockRestore()
  })

  it('does not delete the conversation when the user cancels', async () => {
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(false)
    const wrapper = await mountView()

    const deleteChat = findButtonByText(wrapper, /Удалить чат/)
    deleteChat!.click()
    await flushPromises()

    expect(deleteConversationMock).not.toHaveBeenCalled()
    expect(useCharactersStore().selectedConversationId).toBe('conv-1')

    confirmSpy.mockRestore()
  })
})
