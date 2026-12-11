/**
 * CharacterForm tests (US2 / T042).
 *
 * Covers validation (required/blank name), create payload shaping including
 * friends, edit prefilling, and cancel behavior.
 */

import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import CharacterForm from './CharacterForm.vue'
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
    friends: [{ id: 'f1', name: 'Алексей', relationship: 'друг', notes: 'сосед' }],
    created_at: '2026-01-01T09:00:00.000Z',
    updated_at: '2026-01-01T09:00:00.000Z',
    ...overrides,
  }
}

function buttonByText(wrapper: ReturnType<typeof mount>, text: string) {
  return wrapper.findAll('button').find((button) => button.text().trim() === text)
}

describe('CharacterForm', () => {
  it('blocks submit when the name is blank', async () => {
    const wrapper = mount(CharacterForm, { props: { mode: 'create' } })

    const submit = wrapper.find('form')
    await submit.trigger('submit')

    expect(wrapper.emitted('submit')).toBeUndefined()
    expect(wrapper.text()).toContain('Имя обязательно.')
  })

  it('emits a create payload with trimmed fields and friends', async () => {
    const wrapper = mount(CharacterForm, { props: { mode: 'create' } })

    await wrapper.find('input[name="name"]').setValue('  Мира  ')
    await wrapper.find('textarea[name="lore"]').setValue('Любит шторм.')
    await wrapper.find('input[name="city"]').setValue('Калининград')

    const addFriend = buttonByText(wrapper, 'Добавить друга')
    expect(addFriend).toBeTruthy()
    await addFriend!.trigger('click')

    await wrapper.find('input[name="friend-name-0"]').setValue('Алексей')
    await wrapper.find('input[name="friend-relationship-0"]').setValue('друг')

    await wrapper.find('form').trigger('submit')

    const payload = wrapper.emitted('submit')?.[0]?.[0] as Record<string, unknown>
    expect(payload).toBeTruthy()
    expect(payload.name).toBe('Мира')
    expect(payload.lore).toBe('Любит шторм.')
    expect(payload.city).toBe('Калининград')
    expect(payload.friends).toEqual([
      { name: 'Алексей', relationship: 'друг', notes: null },
    ])
  })

  it('prefills fields when editing an existing character', () => {
    const wrapper = mount(CharacterForm, {
      props: { mode: 'edit', initialCharacter: makeCharacter() },
    })

    expect((wrapper.find('input[name="name"]').element as HTMLInputElement).value).toBe('Мира')
    expect((wrapper.find('textarea[name="lore"]').element as HTMLTextAreaElement).value).toBe(
      'Любит шторм.',
    )
    // Existing friends are prefilled and editable.
    expect((wrapper.find('input[name="friend-name-0"]').element as HTMLInputElement).value).toBe('Алексей')
  })

  it('emits cancel without submitting', async () => {
    const wrapper = mount(CharacterForm, { props: { mode: 'create' } })

    const cancel = buttonByText(wrapper, 'Отмена')
    expect(cancel).toBeTruthy()
    await cancel!.trigger('click')

    expect(wrapper.emitted('cancel')).toHaveLength(1)
    expect(wrapper.emitted('submit')).toBeUndefined()
  })
})
