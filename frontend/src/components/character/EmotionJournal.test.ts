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
  it('is collapsed by default and keeps the count visible', () => {
    const wrapper = mountJournal()

    expect(toggleButton(wrapper).attributes('aria-expanded')).toBe('false')
    expect(wrapper.find('#emotion-journal-body').isVisible()).toBe(false)
    // Collapsed by default, but the entry count is still readable.
    expect(wrapper.find('[aria-label="Количество записей"]').text()).toBe('1')
    expect(wrapper.text()).toContain('Нажмите, чтобы раскрыть')
  })

  it('shows entries after expanding', async () => {
    const wrapper = mountJournal()

    await toggleButton(wrapper).trigger('click')

    expect(wrapper.text()).toContain('Тёплое приветствие')
    expect(wrapper.text()).toContain('Радость')
  })

  it('expands on click and exposes aria-expanded=true', async () => {
    const wrapper = mountJournal()

    await toggleButton(wrapper).trigger('click')

    expect(toggleButton(wrapper).attributes('aria-expanded')).toBe('true')
    const body = wrapper.find('#emotion-journal-body')
    expect(body.isVisible()).toBe(true)
    expect(body.attributes('aria-hidden')).toBe('false')
  })

  it('reports the entry count while collapsed', async () => {
    const wrapper = mountJournal([makeEntry(), makeEntry({ id: 'log-2' })])

    // Collapsed by default: the badge and the hint both expose the count.
    expect(wrapper.find('[aria-label="Количество записей"]').text()).toBe('2')
    expect(wrapper.text()).toContain('2 записей')

    await toggleButton(wrapper).trigger('click')

    expect(wrapper.find('[aria-label="Количество записей"]').text()).toBe('2')
  })

  it('collapses again on a second click', async () => {
    const wrapper = mountJournal()

    await toggleButton(wrapper).trigger('click')
    await toggleButton(wrapper).trigger('click')

    expect(toggleButton(wrapper).attributes('aria-expanded')).toBe('false')
    expect(wrapper.find('#emotion-journal-body').isVisible()).toBe(false)
  })

  it('emits update:expanded with the new state', async () => {
    const wrapper = mountJournal()

    await toggleButton(wrapper).trigger('click')
    expect(wrapper.emitted('update:expanded')?.[0]).toEqual([true])

    await toggleButton(wrapper).trigger('click')
    expect(wrapper.emitted('update:expanded')?.[1]).toEqual([false])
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

  it('shows the empty state only after expanding', async () => {
    const wrapper = mountJournal([])

    // Collapsed: the body is marked hidden for assistive tech too.
    expect(wrapper.find('#emotion-journal-body').attributes('aria-hidden')).toBe('true')
    expect(wrapper.find('.emotion-journal__hint--collapsed').exists()).toBe(true)

    await toggleButton(wrapper).trigger('click')

    expect(wrapper.find('#emotion-journal-body').attributes('aria-hidden')).toBe('false')
    expect(wrapper.find('.emotion-journal__state--empty').exists()).toBe(true)
  })

  it('keeps loading state reachable while expanded', () => {
    const wrapper = mount(EmotionJournal, {
      props: { entries: [], loading: true },
    })

    expect(wrapper.text()).toContain('Загружаю дневник настроения')
  })
})
