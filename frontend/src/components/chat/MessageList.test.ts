/**
 * MessageList scrolling (regression).
 *
 * The timeline used to apply `justify-content: flex-end` directly to the
 * scroll container. With overflowing content that clips messages above the
 * scrollable area, so `scrollHeight` equalled `clientHeight` and the user could
 * not scroll back through the conversation. The content is now wrapped in an
 * inner block and the list stays scrollable.
 */

import { beforeEach, describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import MessageList from './MessageList.vue'
import type { Message } from '@/types/chat'

function makeMessage(
  index: number,
  overrides: Partial<Message> = {},
): Message {
  return {
    id: `m-${index}`,
    role: index % 2 === 0 ? 'user' : 'character',
    content: `Сообщение номер ${index}. `.repeat(6),
    status: 'completed',
    reply_to_message_id: null,
    error: null,
    created_at: '2026-01-01T10:00:00.000Z',
    ...overrides,
  }
}

function mountList(messages: Message[]) {
  return mount(MessageList, {
    props: { messages, characterName: 'Мира' },
    attachTo: document.body,
  })
}

beforeEach(() => {
  document.body.innerHTML = ''
})

describe('MessageList scrolling', () => {
  it('wraps the timeline in a scrollable content block', () => {
    const wrapper = mountList([makeMessage(0), makeMessage(1)])

    const list = wrapper.find('.message-list')
    const content = wrapper.find('.message-list__content')

    expect(content.exists()).toBe(true)
    // The scroller is the outer element, so bottom alignment cannot clip it.
    expect(list.classes()).toContain('message-list')
    expect(content.classes()).toContain('message-list__content')

    wrapper.unmount()
  })

  it('keeps message bubbles inside the content block, not flush in the scroller', () => {
    const wrapper = mountList([makeMessage(0), makeMessage(1)])

    const list = wrapper.find('.message-list')
    const content = wrapper.find('.message-list__content')

    // Every rendered bubble belongs to the inner block, so the scroller itself
    // is free to overflow and scroll.
    expect(content.findAll('.message-bubble').length).toBeGreaterThan(0)
    expect(list.findAll(':scope > .message-bubble').length).toBe(0)

    wrapper.unmount()
  })

  it('keeps the empty state outside the content block', () => {
    const wrapper = mountList([])

    expect(wrapper.find('.message-list__content').exists()).toBe(false)
    expect(wrapper.find('.message-list__empty').exists()).toBe(true)

    wrapper.unmount()
  })

  it('scrolls to the bottom when new messages arrive while pinned', async () => {
    const messages = Array.from({ length: 12 }, (_, index) => makeMessage(index))
    const wrapper = mountList(messages)

    const list = wrapper.find('.message-list').element as HTMLElement
    // jsdom has no layout: emulate overflow so scroll math is meaningful.
    Object.defineProperty(list, 'scrollHeight', { value: 2000, configurable: true })
    Object.defineProperty(list, 'clientHeight', { value: 500, configurable: true })
    list.scrollTop = 0

    await wrapper.setProps({ messages: [...messages, makeMessage(12)] })
    await wrapper.vm.$nextTick()
    await wrapper.vm.$nextTick()

    // No user scroll happened, so the list stays pinned to the newest message.
    expect(list.scrollTop).toBe(2000)

    wrapper.unmount()
  })

  it('does not yank the view down when the user scrolled up', async () => {
    const messages = Array.from({ length: 12 }, (_, index) => makeMessage(index))
    const wrapper = mountList(messages)

    const list = wrapper.find('.message-list').element as HTMLElement
    Object.defineProperty(list, 'scrollHeight', { value: 2000, configurable: true })
    Object.defineProperty(list, 'clientHeight', { value: 500, configurable: true })

    // Simulate the user reading older messages near the top.
    list.scrollTop = 100
    list.dispatchEvent(new Event('scroll'))
    await wrapper.vm.$nextTick()

    const positionBefore = list.scrollTop
    await wrapper.setProps({ messages: [...messages, makeMessage(12)] })
    await wrapper.vm.$nextTick()
    await wrapper.vm.$nextTick()

    expect(list.scrollTop).toBe(positionBefore)

    wrapper.unmount()
  })
})
