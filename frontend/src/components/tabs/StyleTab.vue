<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import ErrorBanner from '@/components/common/ErrorBanner.vue'
import { useCharactersStore } from '@/stores/characters'
import { useStyleStore } from '@/stores/style'
import type {
  StyleChangeEvent,
  StyleParameter,
  StyleParameterName,
} from '@/types/style'

const charactersStore = useCharactersStore()
const styleStore = useStyleStore()

type ResetPhase = 'idle' | 'confirm' | 'pending' | 'success' | 'error'

const resetPhase = ref<ResetPhase>('idle')
const resetMessage = ref<string | null>(null)

const PARAMETER_ORDER: StyleParameterName[] = [
  'initiative',
  'verbosity',
  'formality',
  'humor',
  'topic_focus',
]

const PARAMETER_LABELS: Record<StyleParameterName, string> = {
  initiative: 'Инициативность',
  verbosity: 'Подробность',
  formality: 'Формальность',
  humor: 'Юмор',
  topic_focus: 'Фокус на теме',
}

const PARAMETER_HINTS: Record<StyleParameterName, string> = {
  initiative: 'Насколько персонаж сам предлагает темы и действия',
  verbosity: 'Насколько развёрнутыми получаются ответы',
  formality: 'Насколько официальным или разговорным будет тон',
  humor: 'Сколько в ответах лёгкости и шуток',
  topic_focus: 'Насколько строго персонаж держится темы разговора',
}

const TRIGGER_LABELS: Record<string, string> = {
  feedback_positive: 'Положительная оценка',
  feedback_negative: 'Отрицательная оценка',
  explicit_request: 'Запрос пользователя',
  reset: 'Сброс',
  system_rule: 'Системное правило',
}

const dateTimeFormatter = new Intl.DateTimeFormat('ru-RU', {
  dateStyle: 'medium',
  timeStyle: 'short',
})

interface ParameterRow {
  name: StyleParameterName
  label: string
  hint: string
  value: number
  min: number
  max: number
  defaultValue: number
  percent: number
  isDefault: boolean
}

const selectedCharacterId = computed(() => charactersStore.selectedCharacterId)
const hasSelectedCharacter = computed(() => !!selectedCharacterId.value)
const selectedCharacterName = computed(() => charactersStore.selectedCharacter?.name?.trim() || '')

const parameterRows = computed<ParameterRow[]>(() => {
  const profile = styleStore.profile
  if (!profile) return []

  return PARAMETER_ORDER.flatMap((name) => {
    const parameter = profile.parameters?.[name] as StyleParameter | undefined
    if (!parameter) return []

    const min = toNumber(parameter.min, 0)
    const max = toNumber(parameter.max, 100)
    const value = clamp(toNumber(parameter.value, min), min, max)
    const defaultValue = clamp(toNumber(parameter.default, value), min, max)
    const range = max - min
    const percent = range > 0 ? ((value - min) / range) * 100 : 0

    return [
      {
        name,
        label: PARAMETER_LABELS[name],
        hint: PARAMETER_HINTS[name],
        value,
        min,
        max,
        defaultValue,
        percent,
        isDefault: Math.abs(value - defaultValue) < 0.001,
      },
    ]
  })
})

const hasProfile = computed(() => styleStore.profile !== null)
const hasHistory = computed(() => styleStore.history.length > 0)
const showEmptyState = computed(
  () =>
    hasSelectedCharacter.value &&
    !styleStore.isLoading &&
    !hasProfile.value &&
    !hasHistory.value &&
    !styleStore.error,
)

onMounted(() => {
  syncCharacterContext(selectedCharacterId.value)
})

async function loadStyleData(): Promise<void> {
  if (!selectedCharacterId.value) return
  resetMessage.value = null
  resetPhase.value = 'idle'
  try {
    await styleStore.refresh({ limit: 50 })
  } catch {
    // Store exposes a user-safe error; keep any partial data visible.
  }
}

async function retryLoad(): Promise<void> {
  await loadStyleData()
}

function startResetConfirm(): void {
  if (!hasSelectedCharacter.value) return
  resetMessage.value = null
  resetPhase.value = 'confirm'
}

function cancelReset(): void {
  if (resetPhase.value === 'pending') return
  resetPhase.value = 'idle'
  resetMessage.value = null
}

async function confirmReset(): Promise<void> {
  if (!selectedCharacterId.value || resetPhase.value === 'pending') return
  resetPhase.value = 'pending'
  resetMessage.value = null

  try {
    const response = await styleStore.resetStyleToDefaults({ limit: 50 })
    if (response.reset) {
      resetPhase.value = 'success'
      resetMessage.value = 'Стиль сброшен к настройкам по умолчанию.'
    } else {
      resetPhase.value = 'error'
      resetMessage.value = 'Сброс не был применён. Попробуйте ещё раз.'
    }
  } catch {
    resetPhase.value = 'error'
    resetMessage.value =
      styleStore.error ?? 'Не удалось сбросить стиль. Попробуйте ещё раз.'
  }
}

function syncCharacterContext(characterId: string | null): void {
  resetPhase.value = 'idle'
  resetMessage.value = null
  styleStore.setCharacterId(characterId)
  if (characterId) {
    void loadStyleData()
  }
}

watch(
  selectedCharacterId,
  (characterId) => {
    syncCharacterContext(characterId)
  },
  { immediate: false },
)

function toNumber(value: unknown, fallback: number): number {
  return typeof value === 'number' && Number.isFinite(value) ? value : fallback
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

function formatNumber(value: number): string {
  if (Number.isInteger(value)) return String(value)
  return value.toLocaleString('ru-RU', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  })
}

function formatDateTime(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return dateTimeFormatter.format(date)
}

function formatTrigger(trigger: string): string {
  return TRIGGER_LABELS[trigger] ?? trigger
}

function formatParameterName(parameter: string): string {
  if (parameter in PARAMETER_LABELS) {
    return PARAMETER_LABELS[parameter as StyleParameterName]
  }
  if (parameter === '*') return 'Все параметры'
  if (parameter.startsWith('s_i.')) {
    const axis = parameter.slice('s_i.'.length)
    return `Чувствительность: ${axis || 'параметр'}`
  }
  if (parameter.startsWith('h_i.')) {
    const axis = parameter.slice('h_i.'.length)
    return `Период затухания: ${axis || 'параметр'}`
  }
  return parameter
}

function formatChangeValue(value: StyleChangeEvent['old_value']): string {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'number') return formatNumber(value)
  return String(value)
}

function formatChange(event: StyleChangeEvent): string {
  const before = formatChangeValue(event.old_value)
  const after = formatChangeValue(event.new_value)
  if (before === '—' && after === '—') return 'Изменение зафиксировано'
  return `${before} → ${after}`
}

function changeStatusLabel(event: StyleChangeEvent): string {
  return event.applied ? 'Применено' : 'Без изменений'
}
</script>

<template>
  <section class="style-tab" aria-label="Стиль общения">
    <header class="style-tab__header">
      <div class="style-tab__heading">
        <p class="style-tab__eyebrow">Стиль</p>
        <h2 class="style-tab__title">Как персонаж отвечает</h2>
        <p class="style-tab__subtitle">
          <template v-if="selectedCharacterName">
            Здесь видно настройки стиля персонажа «{{ selectedCharacterName }}», историю изменений и причину каждого изменения.
          </template>
          <template v-else>
            Здесь видно настройки стиля выбранного персонажа, историю изменений и причину каждого изменения.
          </template>
        </p>
      </div>

      <button
        type="button"
        class="style-tab__refresh-btn"
        :disabled="styleStore.isLoading || !hasSelectedCharacter"
        @click="retryLoad"
      >
        Обновить
      </button>
    </header>

    <div
      v-if="!hasSelectedCharacter"
      class="style-tab__state style-tab__state--empty"
      role="status"
      aria-live="polite"
    >
      Выберите персонажа, чтобы посмотреть и настроить его стиль общения.
    </div>

    <div v-else-if="styleStore.isLoading" class="style-tab__state" role="status" aria-live="polite">
      <span class="style-tab__spinner" aria-hidden="true" />
      <span>Загружаем настройки стиля…</span>
    </div>

    <div v-else-if="styleStore.error && !hasProfile && !hasHistory" class="style-tab__error">
      <ErrorBanner
        title="Не удалось загрузить стиль"
        :message="styleStore.error"
        @retry="retryLoad"
      />
    </div>

    <p v-else-if="showEmptyState" class="style-tab__state style-tab__state--empty">
      Настройки стиля пока недоступны.
    </p>

    <template v-else>
      <div
        v-if="styleStore.error && !(resetPhase === 'error' && resetMessage === styleStore.error)"
        class="style-tab__inline-error"
        role="alert"
      >
        <p class="style-tab__inline-error-text">{{ styleStore.error }}</p>
        <button type="button" class="style-tab__inline-retry" @click="retryLoad">
          Повторить
        </button>
      </div>

      <section class="style-tab__section" aria-labelledby="style-params-title">
        <div class="style-tab__section-head">
          <div>
            <p class="style-tab__section-eyebrow">Параметры</p>
            <h3 id="style-params-title" class="style-tab__section-title">Текущие настройки</h3>
          </div>
          <p v-if="styleStore.profile" class="style-tab__meta">
            Обновлено: {{ formatDateTime(styleStore.profile.updated_at) }}
          </p>
        </div>

        <p v-if="!hasProfile" class="style-tab__empty">
          Профиль стиля пока не загружен.
        </p>

        <ul v-else class="style-params" aria-label="Параметры стиля">
          <li
            v-for="row in parameterRows"
            :key="row.name"
            class="style-param"
          >
            <div class="style-param__top">
              <div class="style-param__label-wrap">
                <p class="style-param__label">{{ row.label }}</p>
                <p class="style-param__hint">{{ row.hint }}</p>
              </div>
              <div class="style-param__value-wrap">
                <span class="style-param__value">{{ formatNumber(row.value) }}</span>
                <span class="style-param__range">
                  {{ formatNumber(row.min) }}–{{ formatNumber(row.max) }}
                </span>
              </div>
            </div>

            <div
              class="style-param__track"
              role="meter"
              :aria-label="row.label"
              :aria-valuemin="row.min"
              :aria-valuemax="row.max"
              :aria-valuenow="row.value"
              :aria-valuetext="`${formatNumber(row.value)} из диапазона ${formatNumber(row.min)}–${formatNumber(row.max)}`"
            >
              <span class="style-param__fill" :style="{ width: `${row.percent}%` }" />
            </div>

            <div class="style-param__bottom">
              <span class="style-param__default">
                По умолчанию: {{ formatNumber(row.defaultValue) }}
              </span>
              <span
                class="style-param__badge"
                :class="row.isDefault ? 'style-param__badge--default' : 'style-param__badge--changed'"
              >
                {{ row.isDefault ? 'По умолчанию' : 'Изменено' }}
              </span>
            </div>
          </li>
        </ul>
      </section>

      <section class="style-tab__section" aria-labelledby="style-history-title">
        <div class="style-tab__section-head">
          <div>
            <p class="style-tab__section-eyebrow">История</p>
            <h3 id="style-history-title" class="style-tab__section-title">Что изменилось и почему</h3>
          </div>
          <p class="style-tab__meta">
            {{ hasHistory ? `Записей: ${styleStore.historyTotal || styleStore.history.length}` : 'Пока нет записей' }}
          </p>
        </div>

        <p v-if="!hasHistory" class="style-tab__empty">
          История изменений пока пуста. Когда стиль изменится, здесь появится причина.
        </p>

        <ul v-else class="style-history" aria-label="История изменений стиля">
          <li
            v-for="event in styleStore.history"
            :key="event.id"
            class="style-history__item"
          >
            <div class="style-history__top">
              <p class="style-history__parameter">{{ formatParameterName(event.parameter) }}</p>
              <time class="style-history__time" :datetime="event.created_at">
                {{ formatDateTime(event.created_at) }}
              </time>
            </div>

            <p class="style-history__change">
              <span class="style-history__change-label">Что изменилось:</span>
              <span class="style-history__change-value">{{ formatChange(event) }}</span>
            </p>

            <p class="style-history__reason">
              <span class="style-history__reason-label">Почему:</span>
              <span class="style-history__reason-value">{{ event.reason || 'Причина не указана' }}</span>
            </p>

            <div class="style-history__meta">
              <span class="style-history__chip">{{ formatTrigger(event.trigger) }}</span>
              <span
                class="style-history__chip"
                :class="event.applied ? 'style-history__chip--applied' : 'style-history__chip--muted'"
              >
                {{ changeStatusLabel(event) }}
              </span>
            </div>
          </li>
        </ul>
      </section>

      <section class="style-tab__section style-tab__section--reset" aria-labelledby="style-reset-title">
        <div class="style-tab__section-head">
          <div>
            <p class="style-tab__section-eyebrow">Сброс</p>
            <h3 id="style-reset-title" class="style-tab__section-title">Вернуть стиль по умолчанию</h3>
          </div>
        </div>

        <p class="style-tab__reset-text">
          Сброс вернёт параметры стиля к значениям по умолчанию. История изменений сохранится.
        </p>

        <div
          v-if="resetPhase === 'success' && resetMessage"
          class="style-tab__result style-tab__result--success"
          role="status"
          aria-live="polite"
        >
          {{ resetMessage }}
        </div>

        <div
          v-else-if="resetPhase === 'error' && resetMessage"
          class="style-tab__result style-tab__result--error"
          role="alert"
        >
          {{ resetMessage }}
        </div>

        <div v-if="resetPhase === 'confirm'" class="style-tab__confirm" role="group" aria-label="Подтверждение сброса">
          <p class="style-tab__confirm-text">Сбросить стиль к настройкам по умолчанию?</p>
          <div class="style-tab__actions">
            <button
              type="button"
              class="style-tab__btn style-tab__btn--danger"
              :disabled="styleStore.isLoading"
              @click="confirmReset"
            >
              Да, сбросить
            </button>
            <button
              type="button"
              class="style-tab__btn style-tab__btn--secondary"
              :disabled="styleStore.isLoading"
              @click="cancelReset"
            >
              Отмена
            </button>
          </div>
        </div>

        <div v-else class="style-tab__actions">
          <button
            type="button"
            class="style-tab__btn style-tab__btn--danger"
            :disabled="styleStore.isLoading || resetPhase === 'pending' || !hasProfile"
            @click="startResetConfirm"
          >
            {{ resetPhase === 'pending' ? 'Сбрасываем…' : 'Сбросить стиль' }}
          </button>
          <p v-if="!hasProfile && !styleStore.isLoading" class="style-tab__hint">
            Сброс станет доступен после загрузки профиля.
          </p>
        </div>
      </section>
    </template>
  </section>
</template>

<style scoped>
.style-tab {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  padding: var(--space-xl) var(--space-lg);
  min-width: 0;
  color: var(--color-on-surface);
}

.style-tab__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.style-tab__heading {
  min-width: 0;
}

.style-tab__eyebrow,
.style-tab__section-eyebrow {
  margin: 0 0 4px;
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.style-tab__title {
  margin: 0;
  font: 600 22px/28px var(--font-heading);
  color: var(--color-on-surface);
  letter-spacing: -0.2px;
}

.style-tab__subtitle {
  margin: 6px 0 0;
  max-width: 62ch;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.style-tab__refresh-btn,
.style-tab__inline-retry,
.style-tab__btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 36px;
  padding: 8px 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-outline);
  background: var(--color-surface);
  color: var(--color-on-surface);
  font: 600 12px/16px var(--font-sans);
  cursor: pointer;
  white-space: nowrap;
  transition:
    background-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    border-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    color var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.style-tab__refresh-btn:hover,
.style-tab__inline-retry:hover,
.style-tab__btn--secondary:hover {
  background: var(--color-surface2);
}

.style-tab__refresh-btn:focus-visible,
.style-tab__inline-retry:focus-visible,
.style-tab__btn:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.style-tab__refresh-btn:disabled,
.style-tab__btn:disabled {
  opacity: 0.56;
  cursor: not-allowed;
}

.style-tab__state {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: var(--space-md) 0;
  font: 400 14px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.style-tab__state--empty {
  padding: var(--space-lg);
  border: 1px dashed var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
}

.style-tab__spinner {
  width: 16px;
  height: 16px;
  border: 2px solid var(--color-outline-variant);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: style-tab-spin 0.8s linear infinite;
}

.style-tab__error {
  max-width: 720px;
}

.style-tab__inline-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-md);
  padding: 12px 14px;
  border: 1px solid var(--color-error);
  border-radius: var(--radius-md);
  background: var(--color-error-container);
  color: var(--color-on-error-container);
}

.style-tab__inline-error-text {
  margin: 0;
  font: 400 13px/19px var(--font-sans);
}

.style-tab__inline-retry {
  min-height: 32px;
  padding: 6px 10px;
  background: var(--color-surface);
}

.style-tab__section {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding-top: var(--space-lg);
  border-top: 1px solid var(--color-divider);
}

.style-tab__section-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.style-tab__section-title {
  margin: 0;
  font: 600 16px/22px var(--font-heading);
  color: var(--color-on-surface);
}

.style-tab__meta {
  margin: 0;
  font: 400 11px/16px var(--font-mono, ui-monospace, monospace);
  color: var(--color-on-surface-variant);
  text-align: right;
}

.style-tab__empty {
  margin: 0;
  padding: var(--space-lg);
  border: 1px dashed var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.style-params {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: var(--space-sm);
}

.style-param {
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.style-param__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.style-param__label-wrap {
  min-width: 0;
}

.style-param__label {
  margin: 0;
  font: 600 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.style-param__hint {
  margin: 2px 0 0;
  font: 400 12px/17px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.style-param__value-wrap {
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
}

.style-param__value {
  font: 600 18px/22px var(--font-heading);
  color: var(--color-primary);
  font-variant-numeric: tabular-nums;
}

.style-param__range {
  font: 400 11px/14px var(--font-mono, ui-monospace, monospace);
  color: var(--color-on-surface-variant);
  font-variant-numeric: tabular-nums;
}

.style-param__track {
  margin-top: 10px;
  height: 8px;
  border-radius: var(--radius-full);
  background: var(--color-surface2);
  border: 1px solid var(--color-outline-variant);
  overflow: hidden;
}

.style-param__fill {
  display: block;
  height: 100%;
  min-width: 0;
  border-radius: inherit;
  background: var(--color-primary);
}

.style-param__bottom {
  margin-top: 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
}

.style-param__default {
  font: 400 11px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
  font-variant-numeric: tabular-nums;
}

.style-param__badge,
.style-history__chip {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface2);
  color: var(--color-on-surface-variant);
  font: 500 11px/14px var(--font-sans);
  white-space: nowrap;
}

.style-param__badge--changed {
  border-color: color-mix(in srgb, var(--color-primary) 28%, var(--color-outline-variant));
  background: var(--color-primary-container);
  color: var(--color-on-primary-container);
}

.style-history {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: var(--space-sm);
}

.style-history__item {
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.style-history__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.style-history__parameter {
  margin: 0;
  font: 600 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.style-history__time {
  flex: none;
  font: 400 11px/16px var(--font-mono, ui-monospace, monospace);
  color: var(--color-on-surface-variant);
  white-space: nowrap;
}

.style-history__change,
.style-history__reason {
  margin: 8px 0 0;
  font: 400 13px/19px var(--font-sans);
  color: var(--color-on-surface);
}

.style-history__change-label,
.style-history__reason-label {
  color: var(--color-on-surface-variant);
  margin-right: 6px;
}

.style-history__change-value {
  font-variant-numeric: tabular-nums;
}

.style-history__meta {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.style-history__chip--applied {
  border-color: color-mix(in srgb, var(--color-success) 28%, var(--color-outline-variant));
  background: var(--color-success-container);
  color: var(--color-success);
}

.style-history__chip--muted {
  opacity: 0.9;
}

.style-tab__section--reset {
  padding-bottom: var(--space-sm);
}

.style-tab__reset-text {
  margin: 0;
  max-width: 62ch;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.style-tab__actions {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  flex-wrap: wrap;
}

.style-tab__btn--danger {
  border-color: color-mix(in srgb, var(--color-error) 35%, var(--color-outline));
  color: var(--color-error);
  background: var(--color-surface);
}

.style-tab__btn--danger:hover:not(:disabled) {
  background: var(--color-error-container);
}

.style-tab__btn--secondary {
  background: var(--color-surface);
}

.style-tab__confirm {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  padding: var(--space-md);
  border: 1px solid color-mix(in srgb, var(--color-error) 24%, var(--color-outline-variant));
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--color-error-container) 35%, var(--color-surface));
}

.style-tab__confirm-text {
  margin: 0;
  font: 500 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.style-tab__result {
  padding: 12px 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--color-outline-variant);
  font: 400 13px/19px var(--font-sans);
}

.style-tab__result--success {
  border-color: color-mix(in srgb, var(--color-success) 28%, var(--color-outline-variant));
  background: var(--color-success-container);
  color: var(--color-on-surface);
}

.style-tab__result--error {
  border-color: var(--color-error);
  background: var(--color-error-container);
  color: var(--color-on-error-container);
}

.style-tab__hint {
  margin: 0;
  font: 400 12px/17px var(--font-sans);
  color: var(--color-on-surface-variant);
}

@keyframes style-tab-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 720px) {
  .style-tab {
    padding: var(--space-lg) var(--space-md);
  }

  .style-tab__header,
  .style-tab__section-head,
  .style-param__top,
  .style-history__top,
  .style-tab__inline-error {
    flex-direction: column;
    align-items: flex-start;
  }

  .style-param__value-wrap {
    align-items: flex-start;
  }

  .style-tab__meta {
    text-align: left;
  }

  .style-tab__actions {
    align-items: stretch;
  }

  .style-tab__btn,
  .style-tab__refresh-btn {
    width: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  .style-tab__spinner {
    animation: none;
  }

  .style-tab__refresh-btn,
  .style-tab__inline-retry,
  .style-tab__btn {
    transition: none;
  }
}
</style>
