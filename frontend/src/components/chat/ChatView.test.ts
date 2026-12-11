/**
 * ChatView timeline rendering tests (US1 / T020).
 *
 * Covers: user/character/news_card rendering, typing indicator, error+Retry,
 * no duplicate user message after retry, feedback selected state.
 *
 * ChatView currently reads state from useChatStream; tests mock that boundary
 * so they stay focused on rendering/interaction. T025/T021 may move wiring to
 * Pinia store — keep assertions on visible UI, not internal implementation.
 */

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { mount, VueWrapper } from '@vue/test-utils'
import { computed, ref } from 'vue'

import type { Message } from '@/types/chat'

const {
  loadHistoryMock,
  sendMessageMock,
  retryLastFailedMock,
  dismissNoticeMock,
} = vi.hoisted(() => ({
  loadHistoryMock: vi.fn(),
  sendMessageMock: vi.fn(),
  retryLastFailedMock: vi.fn(),
  dismissNoticeMock: vi.fn(),
}))

type ChatStreamState = {
  messages: ReturnType<typeof ref<Message[]>>
  isTyping: ReturnType<typeof ref<boolean>>
  isBusy: ReturnType<typeof ref<boolean>>
  errorMessage: ReturnType<typeof ref<string | null>>
  noticeMessage: ReturnType<typeof ref<string | null>>
}

let streamState: ChatStreamState

function resetStreamState(overrides: Partial<{
  messages: Message[]
  isTyping: boolean
  isBusy: boolean
  errorMessage: string | null
  noticeMessage: string | null
}> = {}): void {
  streamState = {
    messages: ref(overrides.messages ?? []),
    isTyping: ref(overrides.isTyping ?? false),
    isBusy: ref(overrides.isBusy ?? false),
    errorMessage: ref(overrides.errorMessage ?? null),
    noticeMessage: ref(overrides.noticeMessage ?? null),
  }
}

vi.mock('@/composables/useChatStream', () => ({
  useChatStream: () => ({
    messages: streamState.messages,
    isTyping: streamState.isTyping,
    isBusy: computed(() => streamState.isBusy.value),
    errorMessage: computed(() => streamState.errorMessage.value),
    noticeMessage: streamState.noticeMessage,
    dismissNotice: dismissNoticeMock,
    loadHistory: loadHistoryMock,
    sendMessage: sendMessageMock,
    retryLastFailed: retryLastFailedMock,
  }),
}))

import ChatView from './ChatView.vue'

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

async function mountView(): Promise<VueWrapper> {
  const wrapper = mount(ChatView)
  // onMounted loadHistory is async; let it settle.
  await Promise.resolve()
  await Promise.resolve()
  return wrapper
}

function findButtonByText(wrapper: VueWrapper, pattern: RegExp): HTMLButtonElement | undefined {
  return wrapper.findAll('button').find((btn) => pattern.test(btn.text()))
    ?.element as HTMLButtonElement | undefined
}

describe('ChatView', () => {
  beforeEach(() => {
    loadHistoryMock.mockReset().mockResolvedValue(undefined)
    sendMessageMock.mockReset().mockResolvedValue(undefined)
    retryLastFailedMock.mockReset().mockResolvedValue(undefined)
    dismissNoticeMock.mockReset()
    resetStreamState()
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('renders user and character messages in the timeline', async () => {
    resetStreamState({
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

    const wrapper = await mountView()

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
    resetStreamState({
      messages: [
        makeMessage({ id: 'u1', role: 'user', content: 'Что нового в городе?' }),
        makeNewsCardMessage(),
      ],
    })

    const wrapper = await mountView()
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
    resetStreamState({
      messages: [
        makeNewsCardMessage(),
        makeFictionStoryMessage(),
      ],
    })

    const wrapper = await mountView()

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
    resetStreamState({
      messages: [
        makeMessage({ id: 'u1', role: 'user', content: 'Расскажи что-нибудь' }),
      ],
      isTyping: true,
      isBusy: true,
    })

    const wrapper = await mountView()

    const status = wrapper.find('[role="status"]')
    expect(status.exists()).toBe(true)
    expect(wrapper.text()).toContain('печатает')
  })

  it('shows error and Retry action when reply fails', async () => {
    resetStreamState({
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
      errorMessage: 'Не удалось получить ответ. Попробуйте ещё раз.',
    })

    const wrapper = await mountView()

    expect(wrapper.text()).toContain('Не удалось получить ответ')
    const retryButton = findButtonByText(wrapper, /Повторить/i)
    expect(retryButton, 'Retry button should be visible on failure').toBeTruthy()
  })

  it('retries without duplicating the original user message', async () => {
    resetStreamState({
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
      errorMessage: 'Ошибка генерации',
    })

    const wrapper = await mountView()
    const userMessagesBefore = wrapper.findAll('[aria-label]').filter((n) =>
      n.attributes('aria-label')?.includes('Сообщение Вы'),
    )
    expect(userMessagesBefore).toHaveLength(1)

    const retryButton = findButtonByText(wrapper, /Повторить/i)
    expect(retryButton).toBeTruthy()
    retryButton!.click()
    await Promise.resolve()

    expect(retryLastFailedMock).toHaveBeenCalledTimes(1)

    // Simulate post-retry state: same user message remains, reply is pending again.
    streamState.messages.value = [
      makeMessage({ id: 'u1', role: 'user', content: 'Скажи привет' }),
      makeMessage({
        id: 'c1',
        role: 'character',
        content: '',
        status: 'pending',
        reply_to_message_id: 'u1',
      }),
    ]
    streamState.errorMessage.value = null
    await wrapper.vm.$nextTick()

    const userMessagesAfter = wrapper.findAll('[aria-label]').filter((n) =>
      n.attributes('aria-label')?.includes('Сообщение Вы'),
    )
    expect(userMessagesAfter).toHaveLength(1)
    expect(wrapper.text()).toContain('Скажи привет')
  })

  it('shows feedback controls and reflects selected feedback state for a character reply', async () => {
    resetStreamState({
      messages: [
        makeMessage({ id: 'u1', role: 'user', content: 'Как настроение?' }),
        {
          ...makeMessage({
            id: 'c1',
            role: 'character',
            content: 'Спокойное, спасибо что спросил.',
            reply_to_message_id: 'u1',
          }),
          // Planned feedback field (T021/T025): selected value persisted per message.
          feedback: 'up',
        } as Message & { feedback: 'up' },
      ],
    })

    const wrapper = await mountView()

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
})
