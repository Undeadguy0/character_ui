/**
 * MemoryTab tests (US3 / T042).
 *
 * Covers: delete fact action and empty state rendering.
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

const { listMemoryFactsMock, deleteMemoryFactMock } = vi.hoisted(() => ({
  listMemoryFactsMock: vi.fn(),
  deleteMemoryFactMock: vi.fn(),
}))

vi.mock('@/api/memory', () => ({
  listMemoryFacts: listMemoryFactsMock,
  deleteMemoryFact: deleteMemoryFactMock,
}))

import MemoryTab from './MemoryTab.vue'
import { useCharactersStore } from '@/stores/characters'
import { useMemoryStore } from '@/stores/memory'
import type { Character } from '@/types/character'
import type { MemoryFact } from '@/types/memory'

function makeCharacter(overrides: Partial<Character> = {}): Character {
  return {
    id: 'char-1',
    name: 'Мира',
    system_prompt: 'Ты Мира.',
    backstory: null,
    lore: null,
    city: 'Калининград',
    country: 'Россия',
    friends: [],
    created_at: '2026-01-01T10:00:00.000Z',
    updated_at: '2026-01-01T10:00:00.000Z',
    ...overrides,
  }
}

function makeFact(overrides: Partial<MemoryFact> = {}): MemoryFact {
  return {
    id: 'fact-1',
    subject_type: 'user',
    subject_name: 'Алексей',
    content: 'Любит чай с бергамотом',
    importance: 0.8,
    source_message_id: 'msg-1',
    created_at: '2026-01-01T10:00:00.000Z',
    updated_at: '2026-01-02T10:00:00.000Z',
    last_seen_at: '2026-01-03T10:00:00.000Z',
    ...overrides,
  }
}

function mountTab(options: { selectedCharacterId?: string | null } = {}) {
  const pinia = createPinia()
  setActivePinia(pinia)

  const charactersStore = useCharactersStore(pinia)
  const character = makeCharacter()
  charactersStore.characters = [character]

  const selectedCharacterId =
    options.selectedCharacterId === undefined ? character.id : options.selectedCharacterId
  charactersStore.selectCharacter(selectedCharacterId)

  const wrapper = mount(MemoryTab, {
    global: {
      plugins: [pinia],
    },
  })
  const store = useMemoryStore(pinia)
  return { wrapper, store, charactersStore, pinia, character }
}

describe('MemoryTab', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    listMemoryFactsMock.mockReset()
    deleteMemoryFactMock.mockReset()
  })

  it('shows no-character state when no character is selected', async () => {
    const { wrapper } = mountTab({ selectedCharacterId: null })
    await flushPromises()

    expect(listMemoryFactsMock).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Персонаж не выбран')
    expect(wrapper.text()).toContain('Выберите персонажа, чтобы посмотреть и изменить его память.')
    expect(wrapper.findAll('.memory-fact')).toHaveLength(0)
  })

  it('shows empty state when there are no facts', async () => {
    listMemoryFactsMock.mockResolvedValue({ items: [] })

    const { wrapper, character } = mountTab()
    await flushPromises()

    expect(listMemoryFactsMock).toHaveBeenCalledTimes(1)
    expect(listMemoryFactsMock).toHaveBeenCalledWith(character.id, undefined)
    expect(wrapper.text()).toContain('пока нет фактов')
    expect(wrapper.text()).toContain('Когда в разговоре появится что-то важное')
    expect(wrapper.findAll('.memory-fact')).toHaveLength(0)
  })

  it('deletes a fact when delete action is clicked', async () => {
    const fact = makeFact({ id: 'fact-42', content: 'Живёт в Калининграде' })
    const otherFact = makeFact({ id: 'fact-99', content: 'Работает дизайнером' })

    listMemoryFactsMock.mockResolvedValue({ items: [fact, otherFact] })
    deleteMemoryFactMock.mockResolvedValue(undefined)

    const { wrapper, store, character } = mountTab()
    await flushPromises()

    expect(wrapper.text()).toContain('Живёт в Калининграде')
    expect(wrapper.text()).toContain('Работает дизайнером')

    const deleteButton = wrapper.find('button[aria-label="Удалить факт: Живёт в Калининграде"]')
    expect(deleteButton.exists()).toBe(true)

    await deleteButton.trigger('click')
    await flushPromises()

    // Store performs optimistic removal and calls the API.
    expect(deleteMemoryFactMock).toHaveBeenCalledTimes(1)
    expect(deleteMemoryFactMock).toHaveBeenCalledWith(character.id, 'fact-42')
    expect(store.facts.map((f) => f.id)).toEqual(['fact-99'])

    // Deleted fact is gone, the other remains.
    expect(wrapper.text()).not.toContain('Живёт в Калининграде')
    expect(wrapper.text()).toContain('Работает дизайнером')
    expect(wrapper.findAll('.memory-fact')).toHaveLength(1)
  })

  it('shows an error and keeps facts when delete fails (rollback)', async () => {
    const fact = makeFact({ id: 'fact-1', content: 'Любит море' })
    listMemoryFactsMock.mockResolvedValue({ items: [fact] })
    deleteMemoryFactMock.mockRejectedValue(new Error('Network error'))

    const { wrapper, character } = mountTab()
    await flushPromises()

    expect(listMemoryFactsMock).toHaveBeenCalledWith(character.id, undefined)

    const deleteButton = wrapper.find('button[aria-label="Удалить факт: Любит море"]')
    await deleteButton.trigger('click')
    await flushPromises()

    // Fact is rolled back and a user-safe error is shown.
    expect(wrapper.text()).toContain('Любит море')
    expect(wrapper.text()).toContain('Не удалось обновить память')
    expect(wrapper.text()).toContain('Не удалось удалить факт. Попробуйте ещё раз.')
  })
})
