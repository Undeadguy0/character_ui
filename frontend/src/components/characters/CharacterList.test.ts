/**
 * CharacterList / CharacterCard tests (US2 / T042).
 *
 * Covers the empty state call-to-action, selection, edit/delete actions, error
 * state with retry, and the declarative rendering of a character card.
 */

import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import CharacterList from './CharacterList.vue'
import CharacterCard from './CharacterCard.vue'
import type { Character } from '@/types/character'

function makeCharacter(overrides: Partial<Character> = {}): Character {
  return {
    id: 'char-1',
    name: 'Мира',
    system_prompt: 'Ты Мира.',
    backstory: 'Живёт у моря.',
    lore: 'Любит шторм.',
    city: 'Калининград',
    country: 'Россия',
    friends: [
      { id: 'f1', name: 'Алексей', relationship: 'друг', notes: 'сосед' },
    ],
    created_at: '2026-01-01T09:00:00.000Z',
    updated_at: '2026-01-01T09:00:00.000Z',
    ...overrides,
  }
}

function buttonByText(wrapper: ReturnType<typeof mount>, text: string) {
  return wrapper.findAll('button').find((button) => button.text().includes(text))
}

describe('CharacterList', () => {
  it('shows the zero-character empty state and emits create', async () => {
    const wrapper = mount(CharacterList, { props: { characters: [] } })

    expect(wrapper.text()).toContain('Пока нет персонажей')
    expect(wrapper.text()).toContain('Пока нет ни одного персонажа')

    const createButton = buttonByText(wrapper, 'Создать персонажа')
    expect(createButton).toBeTruthy()
    await createButton!.trigger('click')

    expect(wrapper.emitted('create')).toHaveLength(1)
  })

  it('renders one card per character and a correct count label', () => {
    const wrapper = mount(CharacterList, {
      props: { characters: [makeCharacter(), makeCharacter({ id: 'char-2', name: 'Боб' })] },
    })

    expect(wrapper.findAllComponents(CharacterCard)).toHaveLength(2)
    expect(wrapper.text()).toContain('2 персонажа')
    expect(wrapper.text()).toContain('Мира')
    expect(wrapper.text()).toContain('Боб')
  })

  it('emits select when a character is chosen', async () => {
    const wrapper = mount(CharacterList, {
      props: { characters: [makeCharacter()] },
    })

    const card = wrapper.findComponent(CharacterCard)
    card.vm.$emit('select', 'char-1')

    expect(wrapper.emitted('select')?.[0]).toEqual(['char-1'])
  })

  it('shows the error state and emits retry', async () => {
    const wrapper = mount(CharacterList, {
      props: { characters: [], error: 'Сеть недоступна' },
    })

    expect(wrapper.text()).toContain('Сеть недоступна')
    const retry = buttonByText(wrapper, 'Повторить')
    expect(retry).toBeTruthy()
    await retry!.trigger('click')
    expect(wrapper.emitted('retry')).toHaveLength(1)
  })
})

describe('CharacterCard', () => {
  it('renders identity, place and friends', () => {
    const wrapper = mount(CharacterCard, { props: { character: makeCharacter() } })

    const text = wrapper.text()
    expect(text).toContain('Мира')
    expect(text).toContain('Калининград')
    expect(text).toContain('Россия')
    expect(text).toContain('1 друг')
  })

  it('marks the selected character and emits actions', async () => {
    const wrapper = mount(CharacterCard, {
      props: { character: makeCharacter(), selected: true },
    })

    expect(wrapper.classes().join(' ')).toContain('character-card--selected')

    const edit = buttonByText(wrapper, 'Редактировать')
    const remove = buttonByText(wrapper, 'Удалить')
    expect(edit).toBeTruthy()
    expect(remove).toBeTruthy()

    await edit!.trigger('click')
    expect(wrapper.emitted('edit')?.[0]).toEqual([makeCharacter()])

    // Delete asks for confirmation before emitting.
    await remove!.trigger('click')
    expect(wrapper.emitted('delete')).toBeUndefined()

    const confirm = wrapper.find('.character-card__confirm-actions button')
    expect(confirm.exists()).toBe(true)
    await confirm.trigger('click')
    expect(wrapper.emitted('delete')?.[0]).toEqual(['char-1'])
  })
})
