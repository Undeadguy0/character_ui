/**
 * LoreSuggestionsPanel tests (US3 / T040, refined under T042).
 *
 * Covers the confirmation flow: rendering proposed/current values, accepting a
 * pending suggestion, rejecting it, the "no suggestions" message, and the
 * empty/no-character states. The API layer is mocked; the real Pinia store is
 * exercised so wiring between panel and store is covered too.
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

const {
  listLoreSuggestionsMock,
  generateLoreSuggestionMock,
  acceptLoreSuggestionMock,
  rejectLoreSuggestionMock,
} = vi.hoisted(() => ({
  listLoreSuggestionsMock: vi.fn(),
  generateLoreSuggestionMock: vi.fn(),
  acceptLoreSuggestionMock: vi.fn(),
  rejectLoreSuggestionMock: vi.fn(),
}))

vi.mock('@/api/loreSuggestions', () => ({
  listLoreSuggestions: listLoreSuggestionsMock,
  generateLoreSuggestion: generateLoreSuggestionMock,
  acceptLoreSuggestion: acceptLoreSuggestionMock,
  rejectLoreSuggestion: rejectLoreSuggestionMock,
}))

import LoreSuggestionsPanel from './LoreSuggestionsPanel.vue'
import { useCharactersStore } from '@/stores/characters'
import { ApiError } from '@/api/client'
import type { Character } from '@/types/character'
import type { LoreSuggestion } from '@/types/loreSuggestion'

function makeCharacter(overrides: Partial<Character> = {}): Character {
  return {
    id: 'char-1',
    name: 'Мира',
    system_prompt: 'Ты Мира.',
    backstory: 'Живёт у моря.',
    lore: 'Любит шторм.',
    city: 'Калининград',
    country: 'Россия',
    friends: [],
    created_at: '2026-01-01T09:00:00.000Z',
    updated_at: '2026-01-01T09:00:00.000Z',
    ...overrides,
  }
}

function makeSuggestion(overrides: Partial<LoreSuggestion> = {}): LoreSuggestion {
  return {
    id: 'sug-1',
    character_id: 'char-1',
    status: 'pending',
    proposed_fields: { lore: 'У Миры есть кот Барсик.' },
    current_fields: { lore: 'Любит шторм.' },
    reason: 'Добавлена деталь о коте.',
    source_message_id: null,
    created_at: '2026-01-02T10:00:00.000Z',
    decided_at: null,
    applied_by: null,
    ...overrides,
  }
}

function selectCharacter(id = 'char-1'): void {
  const characters = useCharactersStore()
  characters.characters = [makeCharacter({ id })]
  characters.selectCharacter(id)
}

async function mountPanel() {
  const wrapper = mount(LoreSuggestionsPanel)
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.clearAllMocks()
  listLoreSuggestionsMock.mockResolvedValue({ items: [] })
})

describe('LoreSuggestionsPanel', () => {
  it('asks the user to pick a character when none is selected', async () => {
    const wrapper = await mountPanel()

    expect(wrapper.text()).toContain('Персонаж не выбран')
    expect(listLoreSuggestionsMock).not.toHaveBeenCalled()
  })

  it('shows an empty state when the character has no suggestions', async () => {
    selectCharacter()
    const wrapper = await mountPanel()

    expect(listLoreSuggestionsMock).toHaveBeenCalledWith('char-1', undefined)
    expect(wrapper.text()).toContain('Предложений пока нет')
  })

  it('renders proposed and current values with a reason', async () => {
    selectCharacter()
    listLoreSuggestionsMock.mockResolvedValue({ items: [makeSuggestion()] })

    const wrapper = await mountPanel()

    const text = wrapper.text()
    expect(text).toContain('У Миры есть кот Барсик.')
    expect(text).toContain('Любит шторм.')
    expect(text).toContain('Добавлена деталь о коте.')
    expect(wrapper.findAll('button').some((button) => button.text().includes('Принять'))).toBe(
      true,
    )
  })

  it('accepts a suggestion and reflects the accepted status', async () => {
    selectCharacter()
    listLoreSuggestionsMock.mockResolvedValue({ items: [makeSuggestion()] })
    acceptLoreSuggestionMock.mockResolvedValue({
      suggestion: makeSuggestion({ status: 'accepted', decided_at: '2026-01-03T10:00:00.000Z' }),
      character: makeCharacter({ lore: 'У Миры есть кот Барсик.' }),
    })

    const wrapper = await mountPanel()
    const acceptButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('Принять'))
    expect(acceptButton).toBeTruthy()

    await acceptButton!.trigger('click')
    await flushPromises()

    expect(acceptLoreSuggestionMock).toHaveBeenCalledWith('char-1', 'sug-1')
    expect(wrapper.text()).toContain('Принято')
    expect(
      wrapper.findAll('button').some((button) => button.text().includes('Принять')),
    ).toBe(false)
  })

  it('rejects a suggestion without applying changes', async () => {
    selectCharacter()
    listLoreSuggestionsMock.mockResolvedValue({ items: [makeSuggestion()] })
    rejectLoreSuggestionMock.mockResolvedValue({
      suggestion: makeSuggestion({
        status: 'rejected',
        decided_at: '2026-01-03T10:00:00.000Z',
      }),
      character: makeCharacter(),
    })

    const wrapper = await mountPanel()
    const rejectButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('Отклонить'))
    expect(rejectButton).toBeTruthy()

    await rejectButton!.trigger('click')
    await flushPromises()

    expect(rejectLoreSuggestionMock).toHaveBeenCalledWith('char-1', 'sug-1')
    expect(wrapper.text()).toContain('Отклонено')
    expect(wrapper.text()).toContain('Любит шторм.')
  })

  it('shows a clear message when there are no meaningful suggestions', async () => {
    selectCharacter()
    generateLoreSuggestionMock.mockRejectedValue(
      new ApiError('no_suggestions', 'Нет осмысленных предложений.', 422),
    )

    const wrapper = await mountPanel()
    const generateButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('Предложить'))
    expect(generateButton).toBeTruthy()

    await generateButton!.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('Нет предложений по обновлению лора')
  })

  it('surfaces a generation failure message', async () => {
    selectCharacter()
    generateLoreSuggestionMock.mockRejectedValue(
      new ApiError('generation_failed', 'Модель недоступна.', 422),
    )

    const wrapper = await mountPanel()
    const generateButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('Предложить'))

    await generateButton!.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('Не удалось сгенерировать предложение')
  })
})
