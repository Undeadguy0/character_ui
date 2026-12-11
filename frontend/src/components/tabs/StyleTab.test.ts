/**
 * StyleTab tests (US3 / T042).
 *
 * Covers: reset style action and history reason visibility.
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

const { getStyleProfileMock, listStyleHistoryMock, resetStyleMock } = vi.hoisted(() => ({
  getStyleProfileMock: vi.fn(),
  listStyleHistoryMock: vi.fn(),
  resetStyleMock: vi.fn(),
}))

vi.mock('@/api/style', () => ({
  getStyleProfile: getStyleProfileMock,
  listStyleHistory: listStyleHistoryMock,
  resetStyle: resetStyleMock,
}))

import StyleTab from './StyleTab.vue'
import { useCharactersStore } from '@/stores/characters'
import { useStyleStore } from '@/stores/style'
import type {
  StyleChangeEvent,
  StyleProfileResponse,
  StyleResetResponse,
} from '@/types/style'

function makeProfile(overrides: Partial<StyleProfileResponse> = {}): StyleProfileResponse {
  return {
    character_id: 'mira',
    parameters: {
      initiative: { value: 60, min: 0, max: 100, default: 50 },
      verbosity: { value: 40, min: 0, max: 100, default: 50 },
      formality: { value: 30, min: 0, max: 100, default: 50 },
      humor: { value: 70, min: 0, max: 100, default: 50 },
      topic_focus: { value: 50, min: 0, max: 100, default: 50 },
    },
    sensitivity_overrides: {},
    half_life_overrides: {},
    updated_at: '2026-01-01T10:00:00.000Z',
    ...overrides,
  }
}

function makeDefaultProfile(): StyleProfileResponse {
  return makeProfile({
    parameters: {
      initiative: { value: 50, min: 0, max: 100, default: 50 },
      verbosity: { value: 50, min: 0, max: 100, default: 50 },
      formality: { value: 50, min: 0, max: 100, default: 50 },
      humor: { value: 50, min: 0, max: 100, default: 50 },
      topic_focus: { value: 50, min: 0, max: 100, default: 50 },
    },
    updated_at: '2026-01-02T10:00:00.000Z',
  })
}

function makeHistoryEvent(overrides: Partial<StyleChangeEvent> = {}): StyleChangeEvent {
  return {
    id: 'evt-1',
    created_at: '2026-01-01T09:00:00.000Z',
    trigger: 'feedback_positive',
    reason: 'Пользователю понравился короткий ответ',
    message_id: 'msg-1',
    parameter: 'verbosity',
    old_value: 55,
    new_value: 40,
    applied: true,
    ...overrides,
  }
}

function mountTab(characterId: string | null = 'mira') {
  const pinia = createPinia()
  setActivePinia(pinia)
  const charactersStore = useCharactersStore(pinia)
  charactersStore.selectedCharacterId = characterId

  const wrapper = mount(StyleTab, {
    global: {
      plugins: [pinia],
    },
  })
  const store = useStyleStore(pinia)
  return { wrapper, store, charactersStore, pinia }
}

function findButtonByText(wrapper: ReturnType<typeof mount>, pattern: RegExp) {
  return wrapper.findAll('button').find((btn) => pattern.test(btn.text()))
}

describe('StyleTab', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    getStyleProfileMock.mockReset()
    listStyleHistoryMock.mockReset()
    resetStyleMock.mockReset()
  })

  it('shows history entries with visible reason ("what/why")', async () => {
    getStyleProfileMock.mockResolvedValue(makeProfile())
    listStyleHistoryMock.mockResolvedValue({
      items: [
        makeHistoryEvent({
          id: 'evt-1',
          trigger: 'feedback_negative',
          reason: 'Ответ показался слишком сухим',
          parameter: 'humor',
          old_value: 40,
          new_value: 55,
          applied: true,
        }),
        makeHistoryEvent({
          id: 'evt-2',
          trigger: 'explicit_request',
          reason: 'Пользователь попросил отвечать подробнее',
          parameter: 'verbosity',
          old_value: 30,
          new_value: 50,
          applied: true,
        }),
      ],
      total: 2,
    })

    const { wrapper } = mountTab()
    await flushPromises()

    expect(getStyleProfileMock).toHaveBeenCalledTimes(1)
    expect(getStyleProfileMock).toHaveBeenCalledWith('mira')
    expect(listStyleHistoryMock).toHaveBeenCalledTimes(1)
    expect(listStyleHistoryMock).toHaveBeenCalledWith('mira', { limit: 50 })

    // History section and both reasons are visible.
    expect(wrapper.text()).toContain('История изменений')
    expect(wrapper.text()).toContain('Ответ показался слишком сухим')
    expect(wrapper.text()).toContain('Пользователь попросил отвечать подробнее')

    // "What changed" context is also visible (parameter labels and values).
    expect(wrapper.text()).toContain('Юмор')
    expect(wrapper.text()).toContain('Подробность')
    expect(wrapper.text()).toContain('40')
    expect(wrapper.text()).toContain('55')

    // Trigger labels are human-readable.
    expect(wrapper.text()).toContain('Отрицательная оценка')
    expect(wrapper.text()).toContain('Запрос пользователя')
  })

  it('resets style to defaults after confirmation', async () => {
    const initialProfile = makeProfile()
    const defaultProfile = makeDefaultProfile()
    const resetHistoryEvent = makeHistoryEvent({
      id: 'evt-reset',
      trigger: 'reset',
      reason: 'Стиль возвращён к настройкам по умолчанию',
      parameter: '*',
      old_value: null,
      new_value: null,
      applied: true,
    })

    getStyleProfileMock.mockResolvedValue(initialProfile)
    // First call: initial load; second call: refresh after reset.
    listStyleHistoryMock
      .mockResolvedValueOnce({
        items: [
          makeHistoryEvent({
            id: 'evt-old',
            reason: 'Пользователю понравился короткий ответ',
            parameter: 'verbosity',
            old_value: 55,
            new_value: 40,
          }),
        ],
        total: 1,
      })
      .mockResolvedValueOnce({
        items: [resetHistoryEvent],
        total: 1,
      })

    const resetResponse: StyleResetResponse = {
      reset: true,
      profile: defaultProfile,
      event: {
        trigger: 'reset',
        reason: 'Сброшено пользователем',
        applied: true,
      },
    }
    resetStyleMock.mockResolvedValue(resetResponse)

    const { wrapper, store } = mountTab()
    await flushPromises()

    // Sanity: initial non-default values rendered.
    expect(wrapper.text()).toContain('60')
    expect(findButtonByText(wrapper, /^Сбросить стиль$/)).toBeTruthy()

    // Start reset -> confirmation is shown.
    await findButtonByText(wrapper, /^Сбросить стиль$/)!.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('Сбросить стиль к настройкам по умолчанию?')
    const confirmButton = findButtonByText(wrapper, /^Да, сбросить$/)
    expect(confirmButton).toBeTruthy()
    expect(resetStyleMock).not.toHaveBeenCalled()

    // Confirm reset.
    await confirmButton!.trigger('click')
    await flushPromises()

    expect(resetStyleMock).toHaveBeenCalledTimes(1)
    expect(resetStyleMock).toHaveBeenCalledWith('mira')
    // Store refreshes history after reset (limit 50 as component passes).
    expect(listStyleHistoryMock).toHaveBeenLastCalledWith('mira', { limit: 50 })

    // Success message and default profile are applied.
    expect(wrapper.text()).toContain('Стиль сброшен к настройкам по умолчанию.')
    expect(store.profile?.parameters.initiative.value).toBe(50)
    expect(store.profile?.parameters.verbosity.value).toBe(50)
    expect(store.profile?.parameters.humor.value).toBe(50)

    // History refreshed to show reset event reason.
    expect(wrapper.text()).toContain('Стиль возвращён к настройкам по умолчанию')

    // Reset action is available again after completion.
    const resetButton = findButtonByText(wrapper, /^Сбросить стиль$/)
    expect(resetButton).toBeTruthy()
    expect((resetButton!.element as HTMLButtonElement).disabled).toBe(false)
  })
})
