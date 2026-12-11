/**
 * EmotionJournal collapse behavior (feature 006 / ТЗ §11).
 *
 * The journal must be collapsible without losing state, keep its entry count
 * visible while collapsed, and stay keyboard-accessible.
 */

import { beforeEach, describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import EmotionJournal from './EmotionJournal.vue'
import type { EmotionLogEntry } from '@/types/mood'

function makeEntry(overrides: Partial<EmotionLogEntry> = {}): EmotionLogEntry {
  return {
    id: 'log-1',
    character_id: 'char-1',
    created_at: '2026-01-01T10:00:00.000Z',
    axis: 'joy',
    delta_applied: 0.12,
    reason: 'Тёплое приветствие',
    confidence: 0.8,
    source_type: 'user_message',
    message_id: 'msg-1',
    evaluator_provider: 'jev',
    ...overrides,
  }
}

function mountJournal(entries: EmotionLogEntry[] = [makeEntry()]) {
  return mount(EmotionJournal, { props: { entries } })
}

function toggleButton(wrapper: ReturnType<typeof mount>) {
  return wrapper.find('button[aria-controls="emotion-journal-body"]')
}

describe('EmotionJournal collapse', () => {
  it('is expanded by default and shows entries', () => {
    const wrapper = mountJournal()

    expect(toggleButton(wrapper).attributes('aria-expanded')).toBe('true')
    expect(wrapper.text()).toContain('Тёплое приветствие')
    expect(wrapper.text()).toContain('Радость')
  })

  it('collapses entries on click and exposes aria-expanded=false', async () => {
    const wrapper = mountJournal()

    await toggleButton(wrapper).trigger('click')

    expect(toggleButton(wrapper).attributes('aria-expanded')).toBe('false')
    const body = wrapper.find('#emotion-journal-body')
    expect(body.isVisible()).toBe(false)
    expect(body.attributes('aria-hidden')).toBe('true')
  })

  it('keeps the entry count visible while collapsed', async () => {
    const wrapper = mountJournal([makeEntry(), makeEntry({ id: 'log-2' })])

    await toggleButton(wrapper).trigger('click')

    // The header count badge stays; entries themselves are hidden.
    expect(wrapper.find('[aria-label="Количество записей"]').text()).toBe('2')
    expect(wrapper.text()).toContain('2 записей')
  })

  it('expands again on a second click', async () => {
    const wrapper = mountJournal()

    await toggleButton(wrapper).trigger('click')
    await toggleButton(wrapper).trigger('click')

    expect(toggleButton(wrapper).attributes('aria-expanded')).toBe('true')
    expect(wrapper.find('#emotion-journal-body').isVisible()).toBe(true)
    expect(wrapper.text()).toContain('Тёплое приветствие')
  })

  it('emits update:expanded with the new state', async () => {
    const wrapper = mountJournal()

    await toggleButton(wrapper).trigger('click')
    expect(wrapper.emitted('update:expanded')?.[0]).toEqual([false])

    await toggleButton(wrapper).trigger('click')
    expect(wrapper.emitted('update:expanded')?.[1]).toEqual([true])
  })

  it('respects a controlled expanded=false prop', () => {
    const wrapper = mount(EmotionJournal, {
      props: { entries: [makeEntry()], expanded: false },
    })

    expect(toggleButton(wrapper).attributes('aria-expanded')).toBe('false')
    expect(wrapper.find('#emotion-journal-body').isVisible()).toBe(false)
  })

  it('follows prop changes when controlled', async () => {
    const wrapper = mount(EmotionJournal, {
      props: { entries: [makeEntry()], expanded: true },
    })

    await wrapper.setProps({ expanded: false })

    expect(toggleButton(wrapper).attributes('aria-expanded')).toBe('false')
    expect(wrapper.find('#emotion-journal-body').isVisible()).toBe(false)
  })

  it('renders a collapsible toggle as a real button for keyboard use', () => {
    const wrapper = mountJournal()
    const button = toggleButton(wrapper)

    expect(button.exists()).toBe(true)
    // Native <button type="button"> is focusable and activatable via keyboard.
    expect(button.attributes('type')).toBe('button')
    expect(button.text()).toContain('Дневник настроения')
  })

  it('shows the empty state when expanded and has no entries', () => {
    const wrapper = mountJournal([])

    expect(wrapper.text()).toContain('Пока нет записей')
  })

  it('does not render the empty state while collapsed', async () => {
    const wrapper = mountJournal([])

    await toggleButton(wrapper).trigger('click')

    expect(wrapper.find('#emotion-journal-body').isVisible()).toBe(false)
  })

  it('keeps loading state reachable while expanded', () => {
    const wrapper = mount(EmotionJournal, {
      props: { entries: [], loading: true },
    })

    expect(wrapper.text()).toContain('Загружаю дневник настроения')
  })
})
