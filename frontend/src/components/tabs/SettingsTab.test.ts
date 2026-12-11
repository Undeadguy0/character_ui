/**
 * SettingsTab tests (US4 / T048).
 *
 * Covers secret-safe settings behavior:
 * - no stored secret rendered after load/save
 * - configured status shown
 * - show/hide toggles only the newly typed value
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

const { getSettingsMock, updateSettingsMock, listNewsSourcesMock } = vi.hoisted(() => ({
  getSettingsMock: vi.fn(),
  updateSettingsMock: vi.fn(),
  listNewsSourcesMock: vi.fn(),
}))

vi.mock('@/api/settings', () => ({
  getSettings: getSettingsMock,
  updateSettings: updateSettingsMock,
}))

vi.mock('@/api/news', () => ({
  listNewsSources: listNewsSourcesMock,
  createNewsSource: vi.fn(),
  updateNewsSource: vi.fn(),
  deleteNewsSource: vi.fn(),
  listNewsItems: vi.fn(),
  refreshNews: vi.fn(),
}))

import SettingsTab from './SettingsTab.vue'
import type { SettingsResponse } from '@/types/settings'

function makeSettings(overrides: Partial<SettingsResponse> = {}): SettingsResponse {
  return {
    llm: {
      provider_kind: 'openai_compatible',
      base_url: 'https://api.example.com/v1',
      model: 'gpt-4o-mini',
      api_key_configured: true,
    },
    evaluator: {
      provider_kind: 'jev',
      display_name: 'Jev',
      enabled: true,
      api_key_configured: true,
    },
    ui: {
      secrets_write_only: true,
    },
    updated_at: '2026-01-01T10:00:00.000Z',
    ...overrides,
  }
}

function mountTab() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const wrapper = mount(SettingsTab, {
    global: {
      plugins: [pinia],
    },
  })
  return { wrapper, pinia }
}

function findButtonByText(wrapper: ReturnType<typeof mount>, pattern: RegExp) {
  return wrapper.findAll('button').find((btn) => pattern.test(btn.text()))
}

function getLlmSecretInput(wrapper: ReturnType<typeof mount>) {
  return wrapper.find('input[name="llm_api_key"]')
}

function getEvaluatorSecretInput(wrapper: ReturnType<typeof mount>) {
  return wrapper.find('input[name="evaluator_api_key"]')
}

function getLlmToggle(wrapper: ReturnType<typeof mount>) {
  return wrapper.find('button[aria-label*="API-ключ LLM"]')
}

function getEvaluatorToggle(wrapper: ReturnType<typeof mount>) {
  return wrapper.find('button[aria-label*="API-ключ оценщика"]')
}

describe('SettingsTab', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    getSettingsMock.mockReset()
    updateSettingsMock.mockReset()
    listNewsSourcesMock.mockReset()
    listNewsSourcesMock.mockResolvedValue([])
  })

  it('does not render stored secrets after load and shows configured status', async () => {
    // The API response intentionally contains no secret values, only configured flags.
    getSettingsMock.mockResolvedValue(makeSettings())

    const { wrapper } = mountTab()
    await flushPromises()

    expect(getSettingsMock).toHaveBeenCalledTimes(1)
    expect(wrapper.text()).toContain('Провайдеры и источники')

    // Configured status is visible for both secrets.
    const configuredPills = wrapper.findAll('.status-pill--ok')
    expect(configuredPills).toHaveLength(2)
    expect(wrapper.text()).toContain('Ключ настроен')
    expect(wrapper.text()).not.toContain('Ключ не настроен')

    // Secret inputs exist but are empty (never hydrated from server).
    const llmInput = getLlmSecretInput(wrapper)
    const evalInput = getEvaluatorSecretInput(wrapper)
    expect(llmInput.exists()).toBe(true)
    expect(evalInput.exists()).toBe(true)
    expect((llmInput.element as HTMLInputElement).value).toBe('')
    expect((evalInput.element as HTMLInputElement).value).toBe('')

    // Inputs are masked by default.
    expect(llmInput.attributes('type')).toBe('password')
    expect(evalInput.attributes('type')).toBe('password')

    // No secret-like value is rendered anywhere in the form.
    // (Field names like "llm_api_key" are expected DOM attributes; secret values must not appear.)
    const html = wrapper.html()
    expect(html).not.toContain('sk-')
    expect(html).not.toContain('secret-value')
    expect(wrapper.text()).not.toContain('sk-test')
    expect(html).not.toContain('sk-test')
  })

  it('shows not-configured status when secrets are missing', async () => {
    getSettingsMock.mockResolvedValue(
      makeSettings({
        llm: {
          provider_kind: 'openai_compatible',
          base_url: null,
          model: 'gpt-4o-mini',
          api_key_configured: false,
        },
        evaluator: {
          provider_kind: 'neutral',
          display_name: 'Нейтральный (заглушка)',
          enabled: true,
          api_key_configured: false,
        },
      }),
    )

    const { wrapper } = mountTab()
    await flushPromises()

    const missingPills = wrapper.findAll('.status-pill--missing')
    expect(missingPills).toHaveLength(2)
    expect(wrapper.text()).toContain('Ключ не настроен')
    expect(wrapper.text()).toContain('Ключ не задан. Введите ключ, если провайдеру он нужен.')
  })

  it('show/hide toggles only the newly typed value (no stored secret revealed)', async () => {
    getSettingsMock.mockResolvedValue(makeSettings())

    const { wrapper } = mountTab()
    await flushPromises()

    const llmInput = getLlmSecretInput(wrapper)
    const llmToggle = getLlmToggle(wrapper)
    expect(llmToggle.exists()).toBe(true)

    // Before typing: toggling reveals only an empty value (no stored secret).
    expect((llmInput.element as HTMLInputElement).value).toBe('')
    expect(llmInput.attributes('type')).toBe('password')

    await llmToggle.trigger('click')
    await flushPromises()
    expect(llmInput.attributes('type')).toBe('text')
    expect((llmInput.element as HTMLInputElement).value).toBe('')
    expect(llmToggle.attributes('aria-pressed')).toBe('true')
    expect(llmToggle.attributes('aria-label')).toContain('Скрыть')

    // Type a new secret value.
    await llmInput.setValue('sk-new-typed-secret')
    await flushPromises()
    expect((llmInput.element as HTMLInputElement).value).toBe('sk-new-typed-secret')
    expect(llmInput.attributes('type')).toBe('text')

    // Hide masks the typed value (type=password) but does not erase it.
    await llmToggle.trigger('click')
    await flushPromises()
    expect(llmInput.attributes('type')).toBe('password')
    expect((llmInput.element as HTMLInputElement).value).toBe('sk-new-typed-secret')
    expect(llmToggle.attributes('aria-pressed')).toBe('false')
    expect(llmToggle.attributes('aria-label')).toContain('Показать')

    // Show again reveals the same typed value.
    await llmToggle.trigger('click')
    await flushPromises()
    expect(llmInput.attributes('type')).toBe('text')
    expect((llmInput.element as HTMLInputElement).value).toBe('sk-new-typed-secret')

    // Evaluator field remains independent (untouched, still masked/empty).
    const evalInput = getEvaluatorSecretInput(wrapper)
    expect(evalInput.attributes('type')).toBe('password')
    expect((evalInput.element as HTMLInputElement).value).toBe('')
  })

  it('does not render stored secret after save and clears typed secret inputs', async () => {
    const initial = makeSettings({
      llm: {
        provider_kind: 'openai_compatible',
        base_url: 'https://api.example.com/v1',
        model: 'gpt-4o-mini',
        api_key_configured: false,
      },
      evaluator: {
        provider_kind: 'jev',
        display_name: 'Jev',
        enabled: true,
        api_key_configured: false,
      },
    })
    const saved: SettingsResponse = makeSettings({
      llm: {
        provider_kind: 'openai_compatible',
        base_url: 'https://api.example.com/v1',
        model: 'gpt-4o-mini',
        api_key_configured: true, // configured after save, but secret value never returned
      },
      evaluator: {
        provider_kind: 'jev',
        display_name: 'Jev',
        enabled: true,
        api_key_configured: false,
      },
      updated_at: '2026-01-01T10:05:00.000Z',
    })

    getSettingsMock.mockResolvedValue(initial)
    updateSettingsMock.mockResolvedValue(saved)

    const { wrapper } = mountTab()
    await flushPromises()

    // Initially not configured.
    expect(wrapper.text()).toContain('Ключ не настроен')

    // Type a new LLM secret and reveal it.
    const llmInput = getLlmSecretInput(wrapper)
    const llmToggle = getLlmToggle(wrapper)
    await llmInput.setValue('sk-super-secret-value')
    await llmToggle.trigger('click')
    await flushPromises()
    expect((llmInput.element as HTMLInputElement).value).toBe('sk-super-secret-value')
    expect(llmInput.attributes('type')).toBe('text')

    // Save.
    const saveButton = findButtonByText(wrapper, /Сохранить настройки/)
    expect(saveButton).toBeTruthy()
    expect((saveButton!.element as HTMLButtonElement).disabled).toBe(false)
    await wrapper.find('form.settings-tab__form').trigger('submit')
    await flushPromises()

    expect(updateSettingsMock).toHaveBeenCalledTimes(1)
    const payload = updateSettingsMock.mock.calls[0]![0] as {
      llm: { api_key?: string; model: string }
      evaluator: { api_key?: string }
    }
    // Secret is sent as write-only input.
    expect(payload.llm.api_key).toBe('sk-super-secret-value')
    // Evaluator key was not typed, so it must not be sent.
    expect(payload.evaluator.api_key).toBeUndefined()

    // After save: configured status updated.
    expect(wrapper.text()).toContain('Ключ настроен')
    expect(wrapper.text()).toContain('Настройки сохранены.')

    // Typed secret is cleared and not rendered anywhere.
    const llmInputAfter = getLlmSecretInput(wrapper)
    expect((llmInputAfter.element as HTMLInputElement).value).toBe('')
    expect(llmInputAfter.attributes('type')).toBe('password')

    const html = wrapper.html()
    expect(html).not.toContain('sk-super-secret-value')
    expect(wrapper.text()).not.toContain('sk-super-secret-value')

    // Toggle shows only empty value after save (no stored secret).
    const llmToggleAfter = getLlmToggle(wrapper)
    await llmToggleAfter.trigger('click')
    await flushPromises()
    expect((llmInputAfter.element as HTMLInputElement).value).toBe('')
    expect(llmInputAfter.attributes('type')).toBe('text')
  })
})
