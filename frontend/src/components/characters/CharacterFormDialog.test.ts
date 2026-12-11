/**
 * CharacterFormDialog tests (feature 009 / US2 follow-up).
 *
 * The character editor used to sit inline in the narrow side panel. It now
 * opens as a modal: it must be a labelled dialog, close on Escape and on
 * backdrop click (but not on clicks inside), keep focus inside, and surface
 * submit/cancel to the parent.
 */

import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import CharacterFormDialog from './CharacterFormDialog.vue'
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

function mountDialog(props: Record<string, unknown> = {}) {
  // The dialog teleports to <body>, so assertions query the document, not the
  // wrapper's own tree.
  return mount(CharacterFormDialog, {
    props: { mode: 'create', ...props },
    attachTo: document.body,
  })
}

function inBody(selector: string): HTMLElement | null {
  return document.body.querySelector(selector)
}

function bodyText(): string {
  return document.body.textContent ?? ''
}

describe('CharacterFormDialog', () => {
  it('renders a labelled modal dialog in the body', () => {
    const wrapper = mountDialog()

    const dialog = inBody('[role="dialog"]')
    expect(dialog).not.toBeNull()
    expect(dialog!.getAttribute('aria-modal')).toBe('true')
    expect(dialog!.getAttribute('aria-labelledby')).toBe('character-form-dialog-title')
    expect(inBody('#character-form-dialog-title')?.textContent).toContain('Новый персонаж')

    wrapper.unmount()
  })

  it('shows the edit title and prefills the character', () => {
    const wrapper = mountDialog({ mode: 'edit', initialCharacter: makeCharacter() })

    expect(inBody('#character-form-dialog-title')?.textContent).toContain(
      'Редактирование персонажа',
    )
    const nameInput = inBody('input[name="name"]') as HTMLInputElement | null
    expect(nameInput?.value).toBe('Мира')

    wrapper.unmount()
  })

  it('does not render the inner form header (the dialog owns the title)', () => {
    const wrapper = mountDialog()
    const form = wrapper.findComponent(CharacterForm)

    expect(form.props('showHeader')).toBe(false)

    wrapper.unmount()
  })

  it('closes on Escape', async () => {
    const wrapper = mountDialog()

    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await wrapper.vm.$nextTick()

    expect(wrapper.emitted('close')).toHaveLength(1)

    wrapper.unmount()
  })

  it('closes when the backdrop is clicked directly', async () => {
    const wrapper = mountDialog()

    const backdrop = inBody('.character-form-dialog')!
    backdrop.dispatchEvent(
      new MouseEvent('pointerdown', { bubbles: true, composed: true }),
    )
    await wrapper.vm.$nextTick()

    expect(wrapper.emitted('close')).toHaveLength(1)

    wrapper.unmount()
  })

  it('does not close when the panel itself is clicked', async () => {
    const wrapper = mountDialog()

    const panel = inBody('[role="dialog"]')!
    panel.dispatchEvent(
      new MouseEvent('pointerdown', { bubbles: true, composed: true }),
    )
    await wrapper.vm.$nextTick()

    expect(wrapper.emitted('close')).toBeUndefined()

    wrapper.unmount()
  })

  it('closes via the explicit close button', async () => {
    const wrapper = mountDialog()

    const closeButton = inBody('.character-form-dialog__close') as HTMLButtonElement | null
    closeButton!.click()
    await wrapper.vm.$nextTick()

    expect(wrapper.emitted('close')).toHaveLength(1)

    wrapper.unmount()
  })

  it('forwards submit and cancel from the inner form', async () => {
    const wrapper = mountDialog()
    const form = wrapper.findComponent(CharacterForm)

    form.vm.$emit('submit', { name: 'Мира' })
    form.vm.$emit('cancel')

    expect(wrapper.emitted('submit')?.[0]).toEqual([{ name: 'Мира' }])
    expect(wrapper.emitted('close')).toHaveLength(1)

    wrapper.unmount()
  })

  it('locks page scrolling while open and restores it on unmount', () => {
    expect(document.body.style.overflow).toBe('')

    const wrapper = mountDialog()
    expect(document.body.style.overflow).toBe('hidden')

    wrapper.unmount()
    expect(document.body.style.overflow).toBe('')
  })
})
