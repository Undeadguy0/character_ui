<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'

import { getSafeErrorMessage } from '@/api/client'
import ErrorBanner from '@/components/common/ErrorBanner.vue'
import { useNewsStore } from '@/stores/news'
import { useSettingsStore } from '@/stores/settings'
import type { NewsScope, NewsSource, NewsSourceCreateRequest } from '@/types/news'
import type { EvaluatorProviderKind, LlmProviderKind } from '@/types/settings'

type SaveState = 'idle' | 'saving' | 'success' | 'error'

interface SourceDraft {
  name: string
  feed_url: string
  scope: NewsScope
  enabled: boolean
}

const settingsStore = useSettingsStore()
const newsStore = useNewsStore()

const hasLoadedOnce = ref(false)
const loadError = ref<string | null>(null)

const saveState = ref<SaveState>('idle')
const saveError = ref<string | null>(null)
const saveMessage = ref<string | null>(null)

const showLlmApiKey = ref(false)
const showEvaluatorApiKey = ref(false)

const newSource = reactive<SourceDraft>({
  name: '',
  feed_url: '',
  scope: 'city',
  enabled: true,
})
const isCreatingSource = ref(false)
const sourceActionError = ref<string | null>(null)
const sourceActionMessage = ref<string | null>(null)
const deletingSourceIds = ref<Set<string>>(new Set())
const togglingSourceIds = ref<Set<string>>(new Set())
const editingSourceId = ref<string | null>(null)
const editDraft = reactive<SourceDraft>({
  name: '',
  feed_url: '',
  scope: 'city',
  enabled: true,
})
const isSavingSourceEdit = ref(false)

const LLM_PROVIDER_OPTIONS: Array<{ value: LlmProviderKind; label: string }> = [
  { value: 'openai_compatible', label: 'OpenAI-совместимый провайдер' },
]

const EVALUATOR_PROVIDER_OPTIONS: Array<{ value: EvaluatorProviderKind; label: string }> = [
  { value: 'jev', label: 'Jev' },
  { value: 'http_json', label: 'HTTP JSON' },
  { value: 'openai_compatible', label: 'OpenAI-совместимый' },
  { value: 'rule_based', label: 'Правила (локально)' },
  { value: 'neutral', label: 'Нейтральный (заглушка)' },
]

const SCOPE_OPTIONS: Array<{ value: NewsScope; label: string }> = [
  { value: 'city', label: 'Город' },
  { value: 'country', label: 'Страна' },
]

const isLoading = computed(() => settingsStore.isLoading)
const isSaving = computed(() => saveState.value === 'saving' || settingsStore.isSaving)
const canSave = computed(
  () => !isLoading.value && !isSaving.value && settingsStore.draftLlm.model.trim().length > 0,
)

const sources = computed(() => newsStore.sources)
const sourcesLoading = computed(() => newsStore.isLoading && sources.value.length === 0)
const sourcesError = computed(() => newsStore.error)

const llmApiKeyConfigured = computed(() => settingsStore.llmApiKeyConfigured)
const evaluatorApiKeyConfigured = computed(() => settingsStore.evaluatorApiKeyConfigured)

function clearSecretVisibility(): void {
  showLlmApiKey.value = false
  showEvaluatorApiKey.value = false
}

async function loadSettings(): Promise<void> {
  loadError.value = null
  try {
    await settingsStore.loadSettings()
    hasLoadedOnce.value = true
    // Secret inputs are write-only and must never be populated from the server.
    settingsStore.clearSecretInputs()
    clearSecretVisibility()
  } catch (err) {
    loadError.value = getSafeErrorMessage(
      err,
      'Не удалось загрузить настройки. Попробуйте ещё раз.',
    )
  }
}

async function loadSources(): Promise<void> {
  sourceActionError.value = null
  try {
    await newsStore.loadSources()
  } catch {
    // Store exposes a user-safe error message.
  }
}

function onClearSaveMessage(): void {
  if (saveState.value === 'success') {
    saveState.value = 'idle'
    saveMessage.value = null
  }
  if (saveState.value === 'error') {
    saveState.value = 'idle'
    saveError.value = null
  }
}

async function onSaveSettings(): Promise<void> {
  if (!canSave.value) return

  saveState.value = 'saving'
  saveError.value = null
  saveMessage.value = null

  // Normalize optional fields before save. The store also trims, but keeping the
  // draft tidy makes the UI state predictable.
  settingsStore.draftLlm.base_url = normalizeOptionalText(settingsStore.draftLlm.base_url ?? '')
  settingsStore.draftLlm.model = settingsStore.draftLlm.model.trim()
  settingsStore.draftEvaluator.display_name =
    settingsStore.draftEvaluator.display_name.trim() ||
    defaultEvaluatorDisplayName(settingsStore.draftEvaluator.provider_kind)

  try {
    await settingsStore.saveSettings()
    // Store clears write-only secret inputs after a successful save.
    clearSecretVisibility()
    saveState.value = 'success'
    saveMessage.value = 'Настройки сохранены.'
  } catch (err) {
    const message = getSafeErrorMessage(
      err,
      'Не удалось сохранить настройки. Проверьте значения и попробуйте ещё раз.',
    )
    saveState.value = 'error'
    saveError.value = message
  }
}

function normalizeOptionalText(value: string): string | null {
  const trimmed = value.trim()
  return trimmed ? trimmed : null
}

function defaultEvaluatorDisplayName(kind: EvaluatorProviderKind): string {
  const option = EVALUATOR_PROVIDER_OPTIONS.find((item) => item.value === kind)
  return option?.label ?? 'Оценщик'
}

function onRetryLoad(): void {
  void loadSettings()
}

function configuredLabel(configured: boolean): string {
  return configured ? 'Ключ настроен' : 'Ключ не настроен'
}

function configuredHint(configured: boolean): string {
  return configured
    ? 'Сохранённый ключ не показывается. Чтобы заменить его, введите новый ключ ниже.'
    : 'Ключ не задан. Введите ключ, если провайдеру он нужен.'
}

function scopeLabel(scope: NewsScope): string {
  return scope === 'city' ? 'Город' : 'Страна'
}

function isDeletingSource(sourceId: string): boolean {
  return deletingSourceIds.value.has(sourceId)
}

function isTogglingSource(sourceId: string): boolean {
  return togglingSourceIds.value.has(sourceId)
}

function markSourceAction(setRef: typeof deletingSourceIds, sourceId: string, active: boolean): void {
  const next = new Set(setRef.value)
  if (active) next.add(sourceId)
  else next.delete(sourceId)
  setRef.value = next
}

function resetNewSourceForm(): void {
  newSource.name = ''
  newSource.feed_url = ''
  newSource.scope = 'city'
  newSource.enabled = true
}

async function onCreateSource(): Promise<void> {
  if (isCreatingSource.value) return
  const name = newSource.name.trim()
  const feedUrl = newSource.feed_url.trim()
  if (!name || !feedUrl) {
    sourceActionError.value = 'Укажите название источника и ссылку на RSS/Atom-ленту.'
    sourceActionMessage.value = null
    return
  }

  isCreatingSource.value = true
  sourceActionError.value = null
  sourceActionMessage.value = null
  try {
    const request: NewsSourceCreateRequest = {
      name,
      feed_url: feedUrl,
      scope: newSource.scope,
      enabled: newSource.enabled,
    }
    await newsStore.createSource(request)
    resetNewSourceForm()
    sourceActionMessage.value = 'Источник добавлен.'
  } catch (err) {
    sourceActionError.value = getSafeErrorMessage(
      err,
      'Не удалось добавить источник. Попробуйте ещё раз.',
    )
  } finally {
    isCreatingSource.value = false
  }
}

function startEditSource(source: NewsSource): void {
  editingSourceId.value = source.id
  editDraft.name = source.name
  editDraft.feed_url = source.feed_url
  editDraft.scope = source.scope
  editDraft.enabled = source.enabled
  sourceActionError.value = null
  sourceActionMessage.value = null
}

function cancelEditSource(): void {
  editingSourceId.value = null
  editDraft.name = ''
  editDraft.feed_url = ''
  editDraft.scope = 'city'
  editDraft.enabled = true
}

async function onSaveSourceEdit(source: NewsSource): Promise<void> {
  if (isSavingSourceEdit.value) return
  const name = editDraft.name.trim()
  const feedUrl = editDraft.feed_url.trim()
  if (!name || !feedUrl) {
    sourceActionError.value = 'Название и ссылка на ленту не могут быть пустыми.'
    sourceActionMessage.value = null
    return
  }

  isSavingSourceEdit.value = true
  sourceActionError.value = null
  sourceActionMessage.value = null
  try {
    await newsStore.updateSource(source.id, {
      name,
      feed_url: feedUrl,
      scope: editDraft.scope,
      enabled: editDraft.enabled,
    })
    sourceActionMessage.value = 'Источник обновлён.'
    cancelEditSource()
  } catch (err) {
    sourceActionError.value = getSafeErrorMessage(
      err,
      'Не удалось сохранить источник. Попробуйте ещё раз.',
    )
  } finally {
    isSavingSourceEdit.value = false
  }
}

async function onToggleSourceEnabled(source: NewsSource): Promise<void> {
  if (isTogglingSource(source.id)) return
  markSourceAction(togglingSourceIds, source.id, true)
  sourceActionError.value = null
  sourceActionMessage.value = null
  try {
    await newsStore.updateSource(source.id, { enabled: !source.enabled })
  } catch (err) {
    sourceActionError.value = getSafeErrorMessage(err, 'Не удалось изменить состояние источника.')
  } finally {
    markSourceAction(togglingSourceIds, source.id, false)
  }
}

async function onDeleteSource(source: NewsSource): Promise<void> {
  if (isDeletingSource(source.id)) return
  const confirmed = window.confirm(
    `Удалить источник «${source.name}»? Его новости тоже будут удалены из кэша.`,
  )
  if (!confirmed) return

  markSourceAction(deletingSourceIds, source.id, true)
  sourceActionError.value = null
  sourceActionMessage.value = null
  try {
    await newsStore.removeSource(source.id)
    if (editingSourceId.value === source.id) {
      cancelEditSource()
    }
    sourceActionMessage.value = 'Источник удалён.'
  } catch (err) {
    sourceActionError.value = getSafeErrorMessage(
      err,
      'Не удалось удалить источник. Попробуйте ещё раз.',
    )
  } finally {
    markSourceAction(deletingSourceIds, source.id, false)
  }
}

onMounted(() => {
  void loadSettings()
  void loadSources()
})
</script>

<template>
  <section class="settings-tab" aria-labelledby="settings-tab-title">
    <header class="settings-tab__header">
      <div class="settings-tab__heading">
        <p class="settings-tab__eyebrow">Настройки</p>
        <h2 id="settings-tab-title" class="settings-tab__title">Провайдеры и источники</h2>
        <p class="settings-tab__subtitle">
          Настройте модель, оценщик эмоций и источники новостей. Секретные ключи не показываются и
          не возвращаются в интерфейс.
        </p>
      </div>

      <button
        type="button"
        class="settings-tab__refresh"
        :disabled="isLoading || isSaving"
        @click="onRetryLoad"
      >
        {{ isLoading ? 'Загружаю…' : 'Обновить' }}
      </button>
    </header>

    <div v-if="loadError" class="settings-tab__error">
      <ErrorBanner
        title="Не удалось загрузить настройки"
        :message="loadError"
        @retry="onRetryLoad"
      />
    </div>

    <p
      v-if="isLoading && !hasLoadedOnce"
      class="settings-tab__status"
      role="status"
      aria-live="polite"
    >
      Загружаю настройки…
    </p>

    <form v-else class="settings-tab__form" @submit.prevent="onSaveSettings">
      <section class="settings-section" aria-labelledby="llm-settings-title">
        <div class="settings-section__head">
          <div>
            <p class="settings-section__eyebrow">LLM</p>
            <h3 id="llm-settings-title" class="settings-section__title">Модель для ответов</h3>
            <p class="settings-section__subtitle">
              Провайдер, адрес API и модель, которую персонаж использует для ответов.
            </p>
          </div>
        </div>

        <div class="settings-grid">
          <label class="field">
            <span class="field__label">Провайдер</span>
            <select
              v-model="settingsStore.draftLlm.provider_kind"
              class="field__input field__input--select"
              name="llm_provider_kind"
              @change="onClearSaveMessage"
            >
              <option v-for="option in LLM_PROVIDER_OPTIONS" :key="option.value" :value="option.value">
                {{ option.label }}
              </option>
            </select>
          </label>

          <label class="field">
            <span class="field__label">Модель</span>
            <input
              v-model="settingsStore.draftLlm.model"
              class="field__input"
              type="text"
              name="llm_model"
              autocomplete="off"
              placeholder="например, gpt-4o-mini"
              required
              @input="onClearSaveMessage"
            />
            <span class="field__hint">Название модели в выбранном провайдере.</span>
          </label>

          <label class="field field--full">
            <span class="field__label">Базовый URL (необязательно)</span>
            <input
              v-model="settingsStore.draftLlm.base_url"
              class="field__input"
              type="url"
              name="llm_base_url"
              autocomplete="off"
              placeholder="https://api.example.com/v1"
              inputmode="url"
              @input="onClearSaveMessage"
            />
            <span class="field__hint">Оставьте пустым, если используется адрес провайдера по умолчанию.</span>
          </label>
        </div>

        <div class="secret-card" aria-labelledby="llm-api-key-label">
          <div class="secret-card__top">
            <div>
              <p id="llm-api-key-label" class="secret-card__label">API-ключ LLM</p>
              <p class="secret-card__hint">{{ configuredHint(llmApiKeyConfigured) }}</p>
            </div>
            <span
              class="status-pill"
              :class="llmApiKeyConfigured ? 'status-pill--ok' : 'status-pill--missing'"
              aria-live="polite"
            >
              <span class="status-pill__dot" aria-hidden="true" />
              {{ configuredLabel(llmApiKeyConfigured) }}
            </span>
          </div>

          <div class="secret-input">
            <label class="field field--grow">
              <span class="field__label field__label--sr">Новый API-ключ LLM</span>
              <input
                v-model="settingsStore.llmApiKeyInput"
                class="field__input field__input--mono"
                :type="showLlmApiKey ? 'text' : 'password'"
                name="llm_api_key"
                autocomplete="new-password"
                spellcheck="false"
                placeholder="Введите новый ключ"
                @input="onClearSaveMessage"
              />
            </label>
            <button
              type="button"
              class="secret-input__toggle"
              :aria-pressed="showLlmApiKey"
              :aria-label="showLlmApiKey ? 'Скрыть введённый API-ключ LLM' : 'Показать введённый API-ключ LLM'"
              @click="showLlmApiKey = !showLlmApiKey"
            >
              {{ showLlmApiKey ? 'Скрыть' : 'Показать' }}
            </button>
          </div>

          <p class="secret-card__note">
            Показать можно только значение, которое вы вводите сейчас. Сохранённый ключ не отображается.
          </p>
        </div>
      </section>

      <section class="settings-section" aria-labelledby="evaluator-settings-title">
        <div class="settings-section__head">
          <div>
            <p class="settings-section__eyebrow">Оценщик эмоций</p>
            <h3 id="evaluator-settings-title" class="settings-section__title">Как оцениваются эмоции</h3>
            <p class="settings-section__subtitle">
              Настройки сервиса, который оценивает эмоциональный эффект сообщений.
            </p>
          </div>
        </div>

        <div class="settings-grid">
          <label class="field">
            <span class="field__label">Провайдер оценщика</span>
            <select
              v-model="settingsStore.draftEvaluator.provider_kind"
              class="field__input field__input--select"
              name="evaluator_provider_kind"
              @change="onClearSaveMessage"
            >
              <option
                v-for="option in EVALUATOR_PROVIDER_OPTIONS"
                :key="option.value"
                :value="option.value"
              >
                {{ option.label }}
              </option>
            </select>
          </label>

          <label class="field">
            <span class="field__label">Название в интерфейсе</span>
            <input
              v-model="settingsStore.draftEvaluator.display_name"
              class="field__input"
              type="text"
              name="evaluator_display_name"
              autocomplete="off"
              placeholder="Например, Jev"
              @input="onClearSaveMessage"
            />
            <span class="field__hint">Это имя видно только в интерфейсе.</span>
          </label>

          <label class="field field--full">
            <span class="field__label">Статус оценщика</span>
            <span class="toggle-row">
              <input
                v-model="settingsStore.draftEvaluator.enabled"
                class="toggle-row__input"
                type="checkbox"
                name="evaluator_enabled"
                @change="onClearSaveMessage"
              />
              <span class="toggle-row__text">
                {{ settingsStore.draftEvaluator.enabled ? 'Оценщик включён' : 'Оценщик выключен' }}
              </span>
            </span>
            <span class="field__hint">Когда оценщик выключен, эмоциональная оценка может быть недоступна.</span>
          </label>
        </div>

        <div class="secret-card" aria-labelledby="evaluator-api-key-label">
          <div class="secret-card__top">
            <div>
              <p id="evaluator-api-key-label" class="secret-card__label">API-ключ оценщика</p>
              <p class="secret-card__hint">{{ configuredHint(evaluatorApiKeyConfigured) }}</p>
            </div>
            <span
              class="status-pill"
              :class="evaluatorApiKeyConfigured ? 'status-pill--ok' : 'status-pill--missing'"
              aria-live="polite"
            >
              <span class="status-pill__dot" aria-hidden="true" />
              {{ configuredLabel(evaluatorApiKeyConfigured) }}
            </span>
          </div>

          <div class="secret-input">
            <label class="field field--grow">
              <span class="field__label field__label--sr">Новый API-ключ оценщика</span>
              <input
                v-model="settingsStore.evaluatorApiKeyInput"
                class="field__input field__input--mono"
                :type="showEvaluatorApiKey ? 'text' : 'password'"
                name="evaluator_api_key"
                autocomplete="new-password"
                spellcheck="false"
                placeholder="Введите новый ключ"
                @input="onClearSaveMessage"
              />
            </label>
            <button
              type="button"
              class="secret-input__toggle"
              :aria-pressed="showEvaluatorApiKey"
              :aria-label="showEvaluatorApiKey ? 'Скрыть введённый API-ключ оценщика' : 'Показать введённый API-ключ оценщика'"
              @click="showEvaluatorApiKey = !showEvaluatorApiKey"
            >
              {{ showEvaluatorApiKey ? 'Скрыть' : 'Показать' }}
            </button>
          </div>

          <p class="secret-card__note">
            Показать можно только значение, которое вы вводите сейчас. Сохранённый ключ не отображается.
          </p>
        </div>
      </section>

      <div class="settings-actions">
        <div class="settings-actions__status" aria-live="polite">
          <p v-if="saveState === 'success' && saveMessage" class="settings-actions__message settings-actions__message--success">
            {{ saveMessage }}
          </p>
          <p v-else-if="saveState === 'error' && saveError" class="settings-actions__message settings-actions__message--error" role="alert">
            {{ saveError }}
          </p>
          <p v-else class="settings-actions__message settings-actions__message--muted">
            Секреты сохраняются только на сервере. Пустое поле ключа оставляет текущий ключ без изменений.
          </p>
        </div>

        <button type="submit" class="settings-actions__save" :disabled="!canSave">
          {{ isSaving ? 'Сохраняю…' : 'Сохранить настройки' }}
        </button>
      </div>
    </form>

    <section class="settings-section settings-section--sources" aria-labelledby="news-sources-title">
      <div class="settings-section__head settings-section__head--row">
        <div>
          <p class="settings-section__eyebrow">RSS</p>
          <h3 id="news-sources-title" class="settings-section__title">Источники новостей</h3>
          <p class="settings-section__subtitle">
            Реальные RSS/Atom-источники, из которых персонаж получает новости. Вымышленные истории сюда не относятся.
          </p>
        </div>
        <button
          type="button"
          class="settings-tab__refresh"
          :disabled="newsStore.isLoading || newsStore.isRefreshing"
          @click="loadSources"
        >
          {{ newsStore.isLoading ? 'Загружаю…' : 'Обновить список' }}
        </button>
      </div>

      <p v-if="sourceActionError" class="sources-feedback sources-feedback--error" role="alert">
        {{ sourceActionError }}
      </p>
      <p v-else-if="sourceActionMessage" class="sources-feedback sources-feedback--success" aria-live="polite">
        {{ sourceActionMessage }}
      </p>
      <p v-else-if="sourcesError && sources.length === 0" class="sources-feedback sources-feedback--error" role="alert">
        {{ sourcesError }}
      </p>

      <div class="source-add">
        <h4 class="source-add__title">Добавить источник</h4>
        <div class="settings-grid">
          <label class="field">
            <span class="field__label">Название</span>
            <input
              v-model="newSource.name"
              class="field__input"
              type="text"
              name="new_source_name"
              autocomplete="off"
              placeholder="Например, Калининградские новости"
            />
          </label>

          <label class="field">
            <span class="field__label">Область</span>
            <select v-model="newSource.scope" class="field__input field__input--select" name="new_source_scope">
              <option v-for="option in SCOPE_OPTIONS" :key="option.value" :value="option.value">
                {{ option.label }}
              </option>
            </select>
          </label>

          <label class="field field--full">
            <span class="field__label">Ссылка на RSS/Atom</span>
            <input
              v-model="newSource.feed_url"
              class="field__input field__input--mono"
              type="url"
              name="new_source_feed_url"
              autocomplete="off"
              placeholder="https://example.com/rss.xml"
              inputmode="url"
              spellcheck="false"
            />
          </label>

          <label class="field field--full">
            <span class="field__label">Состояние</span>
            <span class="toggle-row">
              <input v-model="newSource.enabled" class="toggle-row__input" type="checkbox" name="new_source_enabled" />
              <span class="toggle-row__text">{{ newSource.enabled ? 'Источник включён' : 'Источник выключен' }}</span>
            </span>
          </label>
        </div>

        <div class="source-add__actions">
          <button
            type="button"
            class="settings-actions__save settings-actions__save--secondary"
            :disabled="isCreatingSource"
            @click="onCreateSource"
          >
            {{ isCreatingSource ? 'Добавляю…' : 'Добавить источник' }}
          </button>
        </div>
      </div>

      <div class="sources-list-wrap">
        <p v-if="sourcesLoading" class="settings-tab__status" role="status" aria-live="polite">
          Загружаю источники…
        </p>

        <div v-else-if="sources.length === 0" class="settings-tab__empty" role="status" aria-live="polite">
          <p class="settings-tab__empty-title">Источников пока нет</p>
          <p class="settings-tab__empty-text">
            Добавьте RSS/Atom-ленту города или страны, чтобы персонаж мог обсуждать реальные новости.
          </p>
        </div>

        <ul v-else class="sources-list" aria-label="Список источников новостей">
          <li v-for="source in sources" :key="source.id" class="sources-list__item">
            <article class="source-card">
              <div class="source-card__top">
                <div class="source-card__main">
                  <div class="source-card__title-row">
                    <h4 class="source-card__name">{{ source.name }}</h4>
                    <span class="source-card__scope">{{ scopeLabel(source.scope) }}</span>
                    <span
                      class="status-pill status-pill--small"
                      :class="source.enabled ? 'status-pill--ok' : 'status-pill--neutral'"
                    >
                      <span class="status-pill__dot" aria-hidden="true" />
                      {{ source.enabled ? 'Включён' : 'Выключен' }}
                    </span>
                  </div>
                  <p class="source-card__url" :title="source.feed_url">{{ source.feed_url }}</p>
                  <p v-if="source.last_error" class="source-card__error">
                    Последняя ошибка: {{ source.last_error }}
                  </p>
                </div>

                <div class="source-card__actions">
                  <button
                    type="button"
                    class="source-card__btn"
                    :disabled="isTogglingSource(source.id) || isDeletingSource(source.id)"
                    @click="onToggleSourceEnabled(source)"
                  >
                    {{ isTogglingSource(source.id) ? 'Сохраняю…' : (source.enabled ? 'Выключить' : 'Включить') }}
                  </button>
                  <button
                    type="button"
                    class="source-card__btn"
                    :disabled="isSavingSourceEdit"
                    @click="editingSourceId === source.id ? cancelEditSource() : startEditSource(source)"
                  >
                    {{ editingSourceId === source.id ? 'Отмена' : 'Изменить' }}
                  </button>
                  <button
                    type="button"
                    class="source-card__btn source-card__btn--danger"
                    :disabled="isDeletingSource(source.id)"
                    @click="onDeleteSource(source)"
                  >
                    {{ isDeletingSource(source.id) ? 'Удаляю…' : 'Удалить' }}
                  </button>
                </div>
              </div>

              <form
                v-if="editingSourceId === source.id"
                class="source-edit"
                @submit.prevent="onSaveSourceEdit(source)"
              >
                <div class="settings-grid">
                  <label class="field">
                    <span class="field__label">Название</span>
                    <input v-model="editDraft.name" class="field__input" type="text" autocomplete="off" />
                  </label>
                  <label class="field">
                    <span class="field__label">Область</span>
                    <select v-model="editDraft.scope" class="field__input field__input--select">
                      <option v-for="option in SCOPE_OPTIONS" :key="option.value" :value="option.value">
                        {{ option.label }}
                      </option>
                    </select>
                  </label>
                  <label class="field field--full">
                    <span class="field__label">Ссылка на RSS/Atom</span>
                    <input
                      v-model="editDraft.feed_url"
                      class="field__input field__input--mono"
                      type="url"
                      autocomplete="off"
                      inputmode="url"
                      spellcheck="false"
                    />
                  </label>
                  <label class="field field--full">
                    <span class="field__label">Состояние</span>
                    <span class="toggle-row">
                      <input v-model="editDraft.enabled" class="toggle-row__input" type="checkbox" />
                      <span class="toggle-row__text">{{ editDraft.enabled ? 'Источник включён' : 'Источник выключен' }}</span>
                    </span>
                  </label>
                </div>
                <div class="source-edit__actions">
                  <button type="submit" class="source-card__btn source-card__btn--primary" :disabled="isSavingSourceEdit">
                    {{ isSavingSourceEdit ? 'Сохраняю…' : 'Сохранить источник' }}
                  </button>
                  <button type="button" class="source-card__btn" :disabled="isSavingSourceEdit" @click="cancelEditSource">
                    Отмена
                  </button>
                </div>
              </form>
            </article>
          </li>
        </ul>
      </div>
    </section>
  </section>
</template>
<style scoped>
.settings-tab {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  padding: var(--space-xl) var(--space-lg);
  min-width: 0;
  color: var(--color-on-surface);
}

.settings-tab__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.settings-tab__heading {
  min-width: 0;
}

.settings-tab__eyebrow,
.settings-section__eyebrow {
  margin: 0 0 var(--space-xs);
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.settings-tab__title {
  margin: 0;
  font: 600 22px/28px var(--font-heading);
  color: var(--color-on-surface);
  letter-spacing: -0.2px;
}

.settings-tab__subtitle {
  margin: var(--space-xs) 0 0;
  max-width: 62ch;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.settings-tab__refresh {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 36px;
  padding: 7px 14px;
  border: 1px solid var(--color-outline);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-primary);
  font: 600 12px/16px var(--font-sans);
  letter-spacing: 0.2px;
  cursor: pointer;
  white-space: nowrap;
}

.settings-tab__refresh:hover:enabled {
  background: var(--color-surface2);
}

.settings-tab__refresh:focus-visible,
.field__input:focus-visible,
.secret-input__toggle:focus-visible,
.settings-actions__save:focus-visible,
.source-card__btn:focus-visible,
.toggle-row__input:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.settings-tab__refresh:disabled,
.settings-actions__save:disabled,
.secret-input__toggle:disabled,
.source-card__btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.settings-tab__error {
  min-width: 0;
}

.settings-tab__status {
  margin: 0;
  padding: var(--space-lg);
  border: 1px dashed var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.settings-tab__form {
  display: flex;
  flex-direction: column;
  gap: var(--space-xl);
  min-width: 0;
}

.settings-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding-top: var(--space-lg);
  border-top: 1px solid var(--color-divider);
}

.settings-section__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.settings-section__head--row {
  align-items: flex-start;
}

.settings-section__title {
  margin: 0;
  font: 600 16px/22px var(--font-heading);
  color: var(--color-on-surface);
}

.settings-section__subtitle {
  margin: 6px 0 0;
  max-width: 62ch;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.settings-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-md);
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.field--full {
  grid-column: 1 / -1;
}

.field--grow {
  flex: 1;
}

.field__label {
  font: 600 12px/16px var(--font-sans);
  color: var(--color-on-surface);
}

.field__label--sr {
  position: absolute !important;
  width: 1px !important;
  height: 1px !important;
  padding: 0 !important;
  margin: -1px !important;
  overflow: hidden !important;
  clip: rect(0, 1px, 1px, 0) !important;
  white-space: nowrap !important;
  border: 0 !important;
}

.field__hint {
  font: 400 12px/17px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.field__input {
  width: 100%;
  min-width: 0;
  min-height: 42px;
  padding: 9px 12px;
  border: 1px solid var(--color-outline);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-on-surface);
  font: 400 14px/20px var(--font-sans);
  transition:
    border-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    background-color var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.field__input::placeholder {
  color: var(--color-on-surface-variant);
  opacity: 0.8;
}

.field__input:hover:not(:disabled) {
  border-color: var(--color-on-surface-variant);
}

.field__input--select {
  cursor: pointer;
}

.field__input--mono {
  font-family: var(--font-mono);
  font-size: 13px;
}

.secret-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
}

.secret-card__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.secret-card__label {
  margin: 0;
  font: 600 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.secret-card__hint {
  margin: 4px 0 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.secret-card__note {
  margin: 0;
  font: 400 12px/17px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.secret-input {
  display: flex;
  align-items: flex-end;
  gap: var(--space-sm);
}

.secret-input__toggle {
  flex: none;
  min-height: 42px;
  padding: 9px 14px;
  border: 1px solid var(--color-outline);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-on-surface);
  font: 600 12px/16px var(--font-sans);
  cursor: pointer;
  white-space: nowrap;
}

.secret-input__toggle:hover:enabled {
  background: var(--color-surface-container-high);
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  flex: none;
  min-height: 30px;
  padding: 5px 10px;
  border-radius: var(--radius-full);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface);
  font: 600 11px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
  white-space: nowrap;
}

.status-pill--small {
  min-height: 26px;
  padding: 3px 8px;
  gap: 6px;
}

.status-pill__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
  flex: none;
}

.status-pill--ok {
  color: var(--color-provider-ok);
  border-color: color-mix(in srgb, var(--color-provider-ok) 28%, var(--color-outline-variant));
  background: var(--color-provider-ok-container);
}

.status-pill--missing {
  color: var(--color-provider-missing);
  border-color: color-mix(in srgb, var(--color-provider-missing) 28%, var(--color-outline-variant));
  background: var(--color-provider-missing-container);
}

.status-pill--neutral {
  color: var(--color-on-surface-variant);
  background: var(--color-surface-container);
}

.settings-actions {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  padding-top: var(--space-md);
  border-top: 1px solid var(--color-divider);
}

.settings-actions__status {
  min-width: 0;
  flex: 1;
}

.settings-actions__message {
  margin: 0;
  font: 400 13px/20px var(--font-sans);
}

.settings-actions__message--muted {
  color: var(--color-on-surface-variant);
}

.settings-actions__message--success {
  color: var(--color-success);
}

.settings-actions__message--error {
  color: var(--color-error);
}

.settings-actions__save {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 40px;
  padding: 9px 16px;
  border: 1px solid var(--color-primary);
  border-radius: var(--radius-sm);
  background: var(--color-primary);
  color: var(--color-on-primary);
  font: 600 13px/18px var(--font-sans);
  cursor: pointer;
  white-space: nowrap;
}

.settings-actions__save:hover:enabled {
  background: var(--color-primary-pressed);
  border-color: var(--color-primary-pressed);
}

.settings-actions__save--secondary {
  background: var(--color-surface);
  color: var(--color-primary);
  border-color: var(--color-outline);
}

.settings-actions__save--secondary:hover:enabled {
  background: var(--color-surface2);
  border-color: var(--color-primary);
}

/* RSS sources */
.sources-feedback {
  margin: 0;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-outline-variant);
  font: 400 13px/19px var(--font-sans);
}

.sources-feedback--error {
  color: var(--color-error);
  background: var(--color-error-container);
  border-color: color-mix(in srgb, var(--color-error) 28%, var(--color-outline-variant));
}

.sources-feedback--success {
  color: var(--color-success);
  background: var(--color-success-container);
  border-color: color-mix(in srgb, var(--color-success) 28%, var(--color-outline-variant));
}

.source-add {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
}

.source-add__title {
  margin: 0;
  font: 600 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.source-add__actions {
  display: flex;
  justify-content: flex-start;
}

.sources-list-wrap {
  min-width: 0;
}

.settings-tab__empty {
  padding: var(--space-xl) var(--space-lg);
  border: 1px dashed var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
}

.settings-tab__empty-title {
  margin: 0;
  font: 500 16px/24px var(--font-heading);
  color: var(--color-on-surface);
}

.settings-tab__empty-text {
  margin: var(--space-xs) 0 0;
  max-width: 52ch;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.sources-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.sources-list__item {
  min-width: 0;
}

.source-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.source-card__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.source-card__main {
  min-width: 0;
  flex: 1;
}

.source-card__title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.source-card__name {
  margin: 0;
  font: 600 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.source-card__scope {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  background: var(--color-surface2);
  border: 1px solid var(--color-outline-variant);
  font: 500 11px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.source-card__url {
  margin: 6px 0 0;
  font: 400 12px/18px var(--font-mono);
  color: var(--color-on-surface-variant);
  word-break: break-all;
}

.source-card__error {
  margin: 6px 0 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-error);
}

.source-card__actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
  flex: none;
}

.source-card__btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 32px;
  padding: 5px 10px;
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-on-surface);
  font: 600 12px/16px var(--font-sans);
  cursor: pointer;
  white-space: nowrap;
}

.source-card__btn:hover:enabled {
  background: var(--color-surface2);
}

.source-card__btn--primary {
  color: var(--color-primary);
  border-color: color-mix(in srgb, var(--color-primary) 35%, var(--color-outline));
}

.source-card__btn--danger {
  color: var(--color-error);
}

.source-card__btn--danger:hover:enabled {
  background: var(--color-error-container);
  border-color: color-mix(in srgb, var(--color-error) 35%, var(--color-outline-variant));
}

.source-edit {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding-top: var(--space-md);
  border-top: 1px solid var(--color-divider);
}

.source-edit__actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.toggle-row {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 42px;
}

.toggle-row__input {
  width: 18px;
  height: 18px;
  margin: 0;
  accent-color: var(--color-primary);
  cursor: pointer;
  flex: none;
}

.toggle-row__text {
  font: 400 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

@media (max-width: 900px) {
  .source-card__top {
    flex-direction: column;
    align-items: stretch;
  }

  .source-card__actions {
    justify-content: flex-start;
  }
}

@media (max-width: 720px) {
  .settings-tab {
    padding: var(--space-lg) var(--space-md);
  }

  .settings-tab__header,
  .settings-section__head,
  .settings-section__head--row,
  .settings-actions,
  .secret-card__top,
  .secret-input {
    flex-direction: column;
    align-items: stretch;
  }

  .settings-grid {
    grid-template-columns: 1fr;
  }

  .field--full {
    grid-column: auto;
  }

  .settings-tab__refresh,
  .settings-actions__save,
  .secret-input__toggle {
    width: 100%;
  }

  .source-card__actions {
    align-items: stretch;
  }

  .source-card__btn {
    width: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  .field__input {
    transition: none;
  }
}
</style>
