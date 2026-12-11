/**
 * CharacterPanel tests (US2 / T033).
 *
 * Covers: mood panel visibility and hide-show behavior for the emotional
 * background, journal slot visibility, and character-scoped/no-character states.
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { h, nextTick } from 'vue'

const { getMoodMock, listMoodJournalMock } = vi.hoisted(() => ({
  getMoodMock: vi.fn(),
  listMoodJournalMock: vi.fn(),
}))

vi.mock('@/api/mood', () => ({
  getMood: getMoodMock,
  listMoodJournal: listMoodJournalMock,
}))

import CharacterPanel from './CharacterPanel.vue'
import EmotionJournal from './EmotionJournal.vue'
import { useCharactersStore } from '@/stores/characters'
import { useMoodStore } from '@/stores/mood'
import type { Character } from '@/types/character'
import type { EmotionLogEntry, MoodState } from '@/types/mood'

function makeCharacter(overrides: Partial<Character> = {}): Character {
  return {
    id: 'char-1',
    name: 'Мира',
    system_prompt: 'Ты Мира.',
    backstory: 'Живёт у моря.',
    lore: 'Любит калининградские дворики.',
    city: 'Калининград',
    country: 'Россия',
    friends: [],
    created_at: '2026-01-01T09:00:00.000Z',
    updated_at: '2026-01-01T09:00:00.000Z',
    ...overrides,
  }
}

function makeMood(overrides: Partial<MoodState> = {}): MoodState {
  return {
    character_id: 'char-1',
    values: {
      joy: 0.72,
      anger: 0.1,
      sadness: 0.2,
      fear: 0.15,
      interest: 0.55,
      trust: 0.4,
    },
    updated_at: '2026-01-01T10:00:00.000Z',
    ...overrides,
  }
}

function makeJournalEntry(
  partial: Partial<EmotionLogEntry> & Pick<EmotionLogEntry, 'id'>,
): EmotionLogEntry {
  return {
    character_id: 'char-1',
    message_id: 'msg-1',
    source_type: 'user_message',
    axis: 'joy',
    delta_applied: 0.12,
    confidence: 0.86,
    reason: 'Пользователь поделился хорошей новостью',
    evaluator_provider: 'openrouter',
    created_at: '2026-01-01T10:05:00.000Z',
    ...partial,
  }
}

function mountPanel(options?: {
  journalEntries?: EmotionLogEntry[]
  character?: Character | null
}) {
  const pinia = createPinia()
  setActivePinia(pinia)

  const charactersStore = useCharactersStore(pinia)
  const moodStore = useMoodStore(pinia)

  const character =
    options && 'character' in options ? options.character : makeCharacter()
  if (character) {
    charactersStore.characters = [character]
    charactersStore.selectedCharacterId = character.id
    moodStore.setCharacterId(character.id)
  }

  const wrapper = mount(CharacterPanel, {
    global: {
      plugins: [pinia],
    },
    slots: options?.journalEntries
      ? {
          journal: () => h(EmotionJournal, { entries: options.journalEntries }),
        }
      : undefined,
  })

  return { wrapper, moodStore, charactersStore, pinia }
}

function findButtonByText(wrapper: ReturnType<typeof mount>, pattern: RegExp) {
  return wrapper.findAll('button').find((btn) => pattern.test(btn.text()))
}

describe('CharacterPanel', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    getMoodMock.mockReset()
    listMoodJournalMock.mockReset()
  })

  it('shows no-character-selected state when no character is selected', () => {
    const { wrapper } = mountPanel({ character: null })

    expect(wrapper.text()).toContain('Персонаж не выбран')
    expect(wrapper.text()).toContain(
      'Выберите персонажа из списка, чтобы увидеть его профиль, настроение и историю.',
    )
    expect(wrapper.text()).toContain('Выберите персонажа, чтобы увидеть настроение.')
    expect(wrapper.find('[role="meter"][aria-label="Уровень настроения"]').exists()).toBe(false)
  })

  it('shows mood summary panel when mood is loaded', async () => {
    const { wrapper, moodStore } = mountPanel()
    moodStore.mood = makeMood()
    await nextTick()

    // Mood summary content is visible.
    expect(wrapper.text()).toContain('Сейчас')
    expect(wrapper.text()).toContain('настроение')
    // Dominant axis for the fixture is joy (0.72) => "яркая радость".
    expect(wrapper.text()).toContain('яркая радость')
    expect(wrapper.text()).toContain('72 %')

    // Meter exposes the current value.
    const meter = wrapper.find('[role="meter"][aria-label="Уровень настроения"]')
    expect(meter.exists()).toBe(true)
    expect(meter.attributes('aria-valuenow')).toBe('72')

    // No empty/error status should be shown when mood is present.
    expect(wrapper.text()).not.toContain('Настроение появится после первого разговора')
    expect(wrapper.text()).not.toContain('Настроение пока недоступно')
    expect(wrapper.text()).not.toContain('Выберите персонажа, чтобы увидеть настроение.')
  })

  it('shows an empty status when selected character has no mood yet', () => {
    const { wrapper } = mountPanel()

    expect(wrapper.text()).toContain('Настроение появится после первого разговора')
    expect(wrapper.find('[role="meter"][aria-label="Уровень настроения"]').exists()).toBe(false)
  })

  it('shows a loading status while mood is loading without existing mood', async () => {
    getMoodMock.mockReturnValue(new Promise(() => {})) // never resolves

    const { wrapper, moodStore } = mountPanel()
    // Trigger a real in-flight load to exercise the loading branch.
    void moodStore.loadMood()
    await nextTick()

    expect(wrapper.text()).toContain('Загружаю настроение…')
  })

  it('shows an error status when mood failed to load and no mood exists', async () => {
    const { wrapper, moodStore } = mountPanel()
    moodStore.error = 'Ошибка сети'
    await nextTick()

    expect(wrapper.text()).toContain('Настроение пока недоступно')
  })

  it('hides emotional background by default and shows it on toggle', async () => {
    const { wrapper, moodStore } = mountPanel()
    moodStore.mood = makeMood()
    await nextTick()

    // Default: background hidden.
    expect(moodStore.isBackgroundVisible).toBe(false)

    const toggle = findButtonByText(wrapper, /Показать фон|Скрыть фон/)
    expect(toggle, 'background toggle button should exist').toBeTruthy()
    expect(toggle!.text()).toContain('Показать фон')
    expect(toggle!.attributes('aria-pressed')).toBe('false')
    expect(toggle!.attributes('aria-expanded')).toBe('false')
    expect(toggle!.attributes('aria-controls')).toBe('character-panel-mood-bars')

    // Collapsed note visible, MoodBars not rendered.
    expect(wrapper.text()).toContain('Эмоциональный фон скрыт. Чат остаётся доступным.')
    expect(wrapper.find('#character-panel-mood-bars .mood-bars').exists()).toBe(false)

    // Show background.
    await toggle!.trigger('click')
    await nextTick()

    expect(moodStore.isBackgroundVisible).toBe(true)
    expect(toggle!.text()).toContain('Скрыть фон')
    expect(toggle!.attributes('aria-pressed')).toBe('true')
    expect(toggle!.attributes('aria-expanded')).toBe('true')

    // MoodBars becomes visible with axis labels.
    const bars = wrapper.find('#character-panel-mood-bars')
    expect(bars.exists()).toBe(true)
    expect(bars.text()).toContain('Радость')
    expect(bars.text()).toContain('Доверие')
    expect(wrapper.text()).not.toContain('Эмоциональный фон скрыт. Чат остаётся доступным.')
  })

  it('hides emotional background again on second toggle (hide-show behavior)', async () => {
    const { wrapper, moodStore } = mountPanel()
    moodStore.mood = makeMood()
    await nextTick()

    const toggle = findButtonByText(wrapper, /Показать фон|Скрыть фон/)
    expect(toggle).toBeTruthy()

    // Show then hide.
    await toggle!.trigger('click')
    await nextTick()
    expect(wrapper.find('#character-panel-mood-bars .mood-bars').exists()).toBe(true)

    await toggle!.trigger('click')
    await nextTick()

    expect(moodStore.isBackgroundVisible).toBe(false)
    expect(toggle!.text()).toContain('Показать фон')
    expect(toggle!.attributes('aria-pressed')).toBe('false')
    expect(wrapper.find('#character-panel-mood-bars .mood-bars').exists()).toBe(false)
    expect(wrapper.text()).toContain('Эмоциональный фон скрыт. Чат остаётся доступным.')
  })

  it('renders journal slot content (journal visibility) when provided', async () => {
    const entries = [
      makeJournalEntry({
        id: 'e1',
        axis: 'joy',
        delta_applied: 0.12,
        reason: 'Пользователь поделился хорошей новостью',
        created_at: '2026-01-01T10:05:00.000Z',
      }),
      makeJournalEntry({
        id: 'e2',
        axis: 'trust',
        delta_applied: -0.05,
        reason: 'Разговор стал напряжённым',
        confidence: 0.7,
        created_at: '2026-01-01T09:55:00.000Z',
      }),
    ]

    const { wrapper, moodStore } = mountPanel({ journalEntries: entries })
    moodStore.mood = makeMood()
    await nextTick()

    // Journal is visible inside the panel.
    const journal = wrapper.find('[aria-label="Дневник настроения"]')
    expect(journal.exists()).toBe(true)
    expect(journal.text()).toContain('Дневник настроения')
    expect(journal.text()).toContain('Пользователь поделился хорошей новостью')
    expect(journal.text()).toContain('Разговор стал напряжённым')
    expect(journal.text()).toContain('Радость')
    expect(journal.text()).toContain('Доверие')

    // Journal entry count is shown.
    expect(journal.text()).toContain('2')
  })

  it('keeps journal visible when emotional background is hidden', async () => {
    const entries = [
      makeJournalEntry({
        id: 'e1',
        reason: 'Тёплое приветствие',
      }),
    ]

    const { wrapper, moodStore } = mountPanel({ journalEntries: entries })
    moodStore.mood = makeMood()
    // Ensure background is hidden (default), but be explicit.
    moodStore.isBackgroundVisible = false
    await nextTick()

    // Background is hidden.
    expect(wrapper.find('#character-panel-mood-bars .mood-bars').exists()).toBe(false)
    expect(wrapper.text()).toContain('Эмоциональный фон скрыт. Чат остаётся доступным.')

    // Journal remains visible.
    const journal = wrapper.find('[aria-label="Дневник настроения"]')
    expect(journal.exists()).toBe(true)
    expect(journal.text()).toContain('Тёплое приветствие')
  })
})
