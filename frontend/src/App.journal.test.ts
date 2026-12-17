/**
 * App shell journal wiring (regression for feature 006 / ТЗ §11).
 *
 * ``EmotionJournal.vue`` and the mood store's ``journal`` state existed, but
 * nothing rendered the component, so users had no way to see the emotion change
 * history in the UI. These tests mount the real ``App.vue`` and assert the
 * journal is present and populated once a character is selected.
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

const {
  listCharactersMock,
  getMoodMock,
  listMoodJournalMock,
  listConversationsMock,
  listMessagesMock,
} = vi.hoisted(() => ({
  listCharactersMock: vi.fn(),
  getMoodMock: vi.fn(),
  listMoodJournalMock: vi.fn(),
  listConversationsMock: vi.fn(),
  listMessagesMock: vi.fn(),
}))

vi.mock('@/api/characters', async () => {
  const actual = await vi.importActual<typeof import('@/api/characters')>('@/api/characters')
  return {
    ...actual,
    listCharacters: listCharactersMock,
    createCharacter: vi.fn(),
    updateCharacter: vi.fn(),
    deleteCharacter: vi.fn(),
  }
})

vi.mock('@/api/conversations', async () => {
  const actual =
    await vi.importActual<typeof import('@/api/conversations')>('@/api/conversations')
  return {
    ...actual,
    listConversations: listConversationsMock,
    listMessages: listMessagesMock,
  }
})

vi.mock('@/api/mood', async () => {
  const actual = await vi.importActual<typeof import('@/api/mood')>('@/api/mood')
  return { ...actual, getMood: getMoodMock, listMoodJournal: listMoodJournalMock }
})

vi.mock('@/api/news', () => ({
  listNews: vi.fn().mockResolvedValue({ items: [] }),
  listNewsSources: vi.fn().mockResolvedValue({ items: [] }),
  refreshNews: vi.fn(),
  createNewsSource: vi.fn(),
  updateNewsSource: vi.fn(),
  deleteNewsSource: vi.fn(),
}))

vi.mock('@/api/memory', () => ({
  listMemoryFacts: vi.fn().mockResolvedValue({ items: [] }),
  deleteMemoryFact: vi.fn(),
}))

vi.mock('@/api/style', () => ({
  getStyle: vi.fn().mockResolvedValue({
    character_id: 'char-1',
    parameters: {},
  }),
  listStyleHistory: vi.fn().mockResolvedValue({ items: [], total: 0 }),
  submitStyleFeedback: vi.fn(),
  submitStyleRequest: vi.fn(),
  resetStyle: vi.fn(),
}))

vi.mock('@/api/settings', async () => {
  const actual = await vi.importActual<typeof import('@/api/settings')>('@/api/settings')
  return {
    ...actual,
    getSettings: vi.fn().mockResolvedValue({
      llm: {
        provider_kind: 'openai_compatible',
        base_url: '',
        model: 'gpt-4o-mini',
        api_key_configured: false,
      },
      evaluator: {
        provider_kind: 'jev',
        display_name: 'Jev',
        enabled: true,
        api_key_configured: false,
      },
      ui: { secrets_write_only: true },
      updated_at: '2026-01-01T10:00:00.000Z',
    }),
    updateSettings: vi.fn(),
  }
})

vi.mock('@/api/loreSuggestions', () => ({
  listLoreSuggestions: vi.fn().mockResolvedValue({ items: [] }),
  generateLoreSuggestion: vi.fn(),
  acceptLoreSuggestion: vi.fn(),
  rejectLoreSuggestion: vi.fn(),
}))

import App from '@/App.vue'
import EmotionJournal from '@/components/character/EmotionJournal.vue'
import { useCharactersStore } from '@/stores/characters'
import type { Character } from '@/types/character'
import type { EmotionLogEntry, MoodState } from '@/types/mood'

function makeCharacter(overrides: Partial<Character> = {}): Character {
  return {
    id: 'char-1',
    name: 'Мира',
    system_prompt: 'Ты Мира.',
    backstory: 'Живёт у моря.',
    lore: null,
    city: 'Калининград',
    country: 'Россия',
    friends: [],
    created_at: '2026-01-01T09:00:00.000Z',
    updated_at: '2026-01-01T09:00:00.000Z',
    ...overrides,
  }
}

function makeMood(): MoodState {
  return {
    character_id: 'char-1',
    values: { joy: 0.6, anger: 0.4, sadness: 0.4, fear: 0.4, interest: 0.5, trust: 0.5 },
    updated_at: '2026-01-01T10:00:00.000Z',
  }
}

function makeJournalEntry(overrides: Partial<EmotionLogEntry> = {}): EmotionLogEntry {
  return {
    id: 'log-1',
    character_id: 'char-1',
    created_at: '2026-01-01T10:00:00.000Z',
    axis: 'joy',
    delta_applied: 0.05,
    reason: 'Я так счастлив!',
    confidence: 0.8,
    source_type: 'user_message',
    message_id: 'msg-1',
    evaluator_provider: 'jev',
    ...overrides,
  }
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.clearAllMocks()
  listCharactersMock.mockResolvedValue({ items: [makeCharacter()] })
  getMoodMock.mockResolvedValue({ mood: makeMood() })
  listMoodJournalMock.mockResolvedValue({ items: [makeJournalEntry()] })
  listConversationsMock.mockResolvedValue({ items: [] })
  listMessagesMock.mockResolvedValue({ messages: [] })
})

async function mountApp({ openCharacterTab = true } = {}) {
  const wrapper = mount(App)
  await flushPromises()
  // App deliberately does not auto-select a character (no hidden default).
  const charactersStore = useCharactersStore()
  if (charactersStore.characters.length > 0) {
    charactersStore.selectCharacter('char-1')
    await flushPromises()
  }
  if (openCharacterTab) {
    // The journal lives on the full-width "Персонаж" page now.
    const tab = wrapper
      .findAll('[role="tab"]')
      .find((node) => node.text().trim() === 'Персонаж')
    expect(tab).toBeTruthy()
    await tab!.trigger('click')
    await flushPromises()
  }
  return wrapper
}

describe('App journal wiring', () => {
  it('does not render the emotion journal without a selected character', async () => {
    listCharactersMock.mockResolvedValue({ items: [] })
    const wrapper = await mountApp({ openCharacterTab: false })

    expect(wrapper.findComponent(EmotionJournal).exists()).toBe(false)
  })

  it('keeps the journal off the chat page', async () => {
    const wrapper = await mountApp({ openCharacterTab: false })

    // Default tab after selecting is "Чат"; the journal is not shown there.
    expect(wrapper.findComponent(EmotionJournal).exists()).toBe(false)
  })

  it('renders the emotion journal for the selected character', async () => {
    const wrapper = await mountApp()

    const journal = wrapper.findComponent(EmotionJournal)
    expect(journal.exists()).toBe(true)
    expect(journal.text()).toContain('Дневник настроения')
  })

  it('shows journal entries with axis, delta, reason and provider', async () => {
    const wrapper = await mountApp()
    const journal = wrapper.findComponent(EmotionJournal)

    const text = journal.text()
    expect(text).toContain('Радость')
    expect(text).toContain('Я так счастлив!')
    expect(text).toContain('jev')
    expect(journal.props('entries')).toHaveLength(1)
  })

  it('loads journal from the character-scoped endpoint', async () => {
    await mountApp()

    expect(listMoodJournalMock).toHaveBeenCalledWith('char-1', undefined)
  })
})
