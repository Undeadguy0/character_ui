<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import type { EmotionLogEntry, EmotionLogSourceType, MoodAxis } from '@/types/mood'

interface AxisMeta {
  label: string
  colorVar: string
}

const AXIS_META: Record<MoodAxis, AxisMeta> = {
  joy: { label: 'Радость', colorVar: 'var(--color-mood-joy)' },
  anger: { label: 'Гнев', colorVar: 'var(--color-mood-anger)' },
  sadness: { label: 'Грусть', colorVar: 'var(--color-mood-sadness)' },
  fear: { label: 'Страх', colorVar: 'var(--color-mood-fear)' },
  interest: { label: 'Интерес', colorVar: 'var(--color-mood-interest)' },
  trust: { label: 'Доверие', colorVar: 'var(--color-mood-trust)' },
}

const SOURCE_LABELS: Record<EmotionLogSourceType, string> = {
  user_message: 'Сообщение пользователя',
  character_message: 'Сообщение персонажа',
  life_event: 'Событие жизни',
  news_reaction: 'Реакция на новость',
  system: 'Система',
}

const props = withDefaults(
  defineProps<{
    /** Journal entries, expected newest-first (as returned by API). */
    entries?: EmotionLogEntry[]
    /** Shows loading placeholders. */
    loading?: boolean
    /** User-safe error message to display. */
    error?: string | null
    /** Whether the journal is expanded; collapsed by default to save space. */
    expanded?: boolean
  }>(),
  {
    entries: () => [],
    loading: false,
    error: null,
    expanded: false,
  },
)

const emit = defineEmits<{
  'update:expanded': [expanded: boolean]
}>()

/** Local mirror so the journal still collapses without a parent v-model. */
const localExpanded = ref(props.expanded)

const isExpanded = computed(() => localExpanded.value)

function toggleExpanded(): void {
  const next = !localExpanded.value
  localExpanded.value = next
  emit('update:expanded', next)
}

// Follow the parent when it controls expansion explicitly.
watch(
  () => props.expanded,
  (value) => {
    localExpanded.value = value
  },
)

const hasEntries = computed(() => props.entries.length > 0)

const showEmpty = computed(() => !props.loading && !props.error && !hasEntries.value)
const showError = computed(() => !props.loading && !!props.error && !hasEntries.value)
const showList = computed(() => hasEntries.value)

function axisLabel(axis: MoodAxis): string {
  return AXIS_META[axis]?.label ?? axis
}

function axisColor(axis: MoodAxis): string {
  return AXIS_META[axis]?.colorVar ?? 'var(--color-on-surface-variant)'
}

function sourceLabel(sourceType: EmotionLogSourceType): string {
  return SOURCE_LABELS[sourceType] ?? sourceType
}

function formatTime(iso: string): string {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}

function isoTitle(iso: string): string | undefined {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return undefined
  return date.toISOString()
}

function formatDelta(delta: number): string {
  if (!Number.isFinite(delta)) return '0%'
  const percent = delta * 100
  const rounded = Math.round(percent * 10) / 10
  const abs = Math.abs(rounded)
  const sign = rounded > 0 ? '+' : rounded < 0 ? '−' : ''
  // Show integer when whole, otherwise one decimal (ru locale uses comma).
  const numberText = Number.isInteger(abs) ? String(abs) : abs.toLocaleString('ru-RU', {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  })
  return `${sign}${numberText}%`
}

function deltaTone(delta: number): 'positive' | 'negative' | 'neutral' {
  if (!Number.isFinite(delta) || delta === 0) return 'neutral'
  return delta > 0 ? 'positive' : 'negative'
}

function formatConfidence(confidence: number): string {
  if (!Number.isFinite(confidence)) return '—'
  const clamped = Math.min(1, Math.max(0, confidence))
  return `${Math.round(clamped * 100)}%`
}

function confidenceText(entry: EmotionLogEntry): string {
  return `уверенность ${formatConfidence(entry.confidence)}`
}

function sourceContext(entry: EmotionLogEntry): string {
  const parts: string[] = [sourceLabel(entry.source_type)]
  const provider = entry.evaluator_provider?.trim()
  if (provider) {
    parts.push(`оценщик: ${provider}`)
  }
  return parts.join(' · ')
}

function entryAriaLabel(entry: EmotionLogEntry): string {
  const time = formatTime(entry.created_at)
  const delta = formatDelta(entry.delta_applied)
  const conf = formatConfidence(entry.confidence)
  return `${time}, ${axisLabel(entry.axis)}, изменение ${delta}, причина: ${entry.reason}, уверенность ${conf}, источник: ${sourceLabel(entry.source_type)}`
}
</script>

<template>
  <section class="emotion-journal" aria-label="Дневник настроения">
    <header class="emotion-journal__header">
      <div class="emotion-journal__title-wrap">
        <p class="emotion-journal__eyebrow">Журнал</p>
        <h3 class="emotion-journal__title">
          <button
            type="button"
            class="emotion-journal__toggle"
            :aria-expanded="isExpanded"
            :aria-pressed="isExpanded"
            aria-controls="emotion-journal-body"
            @click="toggleExpanded"
          >
            <span class="emotion-journal__toggle-chevron" aria-hidden="true">
              <svg
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                :class="{ 'emotion-journal__toggle-chevron--collapsed': !isExpanded }"
              >
                <path d="m6 9 6 6 6-6" />
              </svg>
            </span>
            <span>Дневник настроения</span>
          </button>
        </h3>
      </div>
      <p v-if="hasEntries" class="emotion-journal__count" aria-label="Количество записей">
        {{ entries.length }}
      </p>
    </header>

    <p v-if="isExpanded" class="emotion-journal__hint">
      Что повлияло на настроение: время, эмоция, изменение и причина.
    </p>
    <p v-else class="emotion-journal__hint emotion-journal__hint--collapsed">
      Свернуто<template v-if="hasEntries"> · {{ entries.length }} записей</template>.
      Нажмите, чтобы раскрыть.
    </p>

    <div
      v-show="isExpanded"
      id="emotion-journal-body"
      class="emotion-journal__body"
      :aria-hidden="!isExpanded"
    >
      <div
        v-if="loading && !hasEntries"
        class="emotion-journal__loading"
        role="status"
        aria-live="polite"
        aria-label="Загрузка дневника настроения"
      >
        <ul class="emotion-journal__skeleton-list" aria-hidden="true">
          <li v-for="n in 3" :key="n" class="emotion-journal__skeleton-item">
            <span class="emotion-journal__skeleton-line emotion-journal__skeleton-line--meta" />
            <span class="emotion-journal__skeleton-line emotion-journal__skeleton-line--body" />
            <span class="emotion-journal__skeleton-line emotion-journal__skeleton-line--reason" />
          </li>
        </ul>
        <span class="sr-only">Загружаю дневник настроения…</span>
      </div>

      <p
        v-else-if="showError"
        class="emotion-journal__state emotion-journal__state--error"
        role="status"
        aria-live="polite"
      >
        <span class="emotion-journal__state-title">Не удалось показать дневник</span>
        <span class="emotion-journal__state-body">{{ error }}</span>
      </p>

      <div
        v-else-if="showEmpty"
        class="emotion-journal__state emotion-journal__state--empty"
        role="status"
        aria-live="polite"
      >
        <span class="emotion-journal__state-icon" aria-hidden="true">
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
            <path d="M14 2v6h6" />
            <path d="M16 13H8" />
            <path d="M16 17H8" />
            <path d="M10 9H8" />
          </svg>
        </span>
        <span class="emotion-journal__state-title">Пока нет записей</span>
        <span class="emotion-journal__state-body">
          Когда настроение изменится, здесь появится причина и время.
        </span>
      </div>

      <ul
        v-else-if="showList"
        class="emotion-journal__list"
        aria-label="Записи дневника настроения"
      >
        <li
          v-for="entry in entries"
          :key="entry.id"
          class="emotion-journal__item"
          :aria-label="entryAriaLabel(entry)"
        >
          <div class="emotion-journal__row-top">
            <time
              class="emotion-journal__time"
              :datetime="isoTitle(entry.created_at)"
            >
              <span class="sr-only">Время: </span>{{ formatTime(entry.created_at) }}
            </time>

            <span class="emotion-journal__axis">
              <span
                class="emotion-journal__axis-dot"
                :style="{ backgroundColor: axisColor(entry.axis) }"
                aria-hidden="true"
              />
              <span class="emotion-journal__axis-label">
                <span class="sr-only">Эмоция: </span>{{ axisLabel(entry.axis) }}
              </span>
            </span>

            <span
              class="emotion-journal__delta"
              :class="`emotion-journal__delta--${deltaTone(entry.delta_applied)}`"
              :aria-label="`Изменение: ${formatDelta(entry.delta_applied)}`"
            >
              <span class="sr-only">Изменение: </span>{{ formatDelta(entry.delta_applied) }}
            </span>
          </div>

          <p class="emotion-journal__reason">
            <span class="emotion-journal__reason-label">Причина:</span>
            <span class="emotion-journal__reason-text">{{ entry.reason }}</span>
          </p>

          <div class="emotion-journal__meta">
            <span class="emotion-journal__confidence">
              {{ confidenceText(entry) }}
            </span>
            <span class="emotion-journal__meta-sep" aria-hidden="true">·</span>
            <span class="emotion-journal__source">
              <span class="sr-only">Источник: </span>{{ sourceContext(entry) }}
            </span>
          </div>
        </li>
      </ul>
    </div>
  </section>
</template>

<style scoped>
.emotion-journal {
  min-width: 0;
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-on-surface);
}

.emotion-journal__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.emotion-journal__title-wrap {
  min-width: 0;
}

.emotion-journal__eyebrow {
  margin: 0 0 2px;
  font: 500 10px/14px var(--font-sans);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.emotion-journal__title {
  margin: 0;
  font: 600 16px/22px var(--font-heading);
  color: var(--color-on-surface);
}

.emotion-journal__toggle {
  appearance: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin: 0;
  padding: 0;
  border: 0;
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
  border-radius: var(--radius-xs, 4px);
}

.emotion-journal__toggle:hover {
  color: var(--color-primary);
}

.emotion-journal__toggle:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 3px;
}

.emotion-journal__toggle-chevron {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  color: var(--color-on-surface-variant);
  transition: transform var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.emotion-journal__toggle-chevron--collapsed {
  transform: rotate(-90deg);
}

.emotion-journal__hint--collapsed {
  margin-top: 6px;
}

.emotion-journal__count {
  margin: 0;
  flex: 0 0 auto;
  min-width: 20px;
  padding: 2px 6px;
  border-radius: var(--radius-full, 9999px);
  background: var(--color-surface2);
  border: 1px solid var(--color-outline-variant);
  font: 500 10px/14px var(--font-mono, ui-monospace, SFMono-Regular, monospace);
  color: var(--color-on-surface-variant);
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.emotion-journal__hint {
  margin: 6px 0 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

/* Loading skeleton */
.emotion-journal__loading {
  margin-top: var(--space-md);
}

.emotion-journal__skeleton-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
}

.emotion-journal__skeleton-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 0;
  border-bottom: 1px solid var(--color-divider, var(--color-outline-variant));
}

.emotion-journal__skeleton-item:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}

.emotion-journal__skeleton-line {
  display: block;
  height: 10px;
  border-radius: 4px;
  background: linear-gradient(
    90deg,
    var(--color-skeleton, #efe7d8) 25%,
    var(--color-skeleton-highlight, #fffcf6) 50%,
    var(--color-skeleton, #efe7d8) 75%
  );
  background-size: 200% 100%;
  animation: emotion-journal-shimmer 1.6s linear infinite;
}

.emotion-journal__skeleton-line--meta {
  width: 58%;
}

.emotion-journal__skeleton-line--body {
  width: 40%;
}

.emotion-journal__skeleton-line--reason {
  width: 88%;
  height: 12px;
}

@keyframes emotion-journal-shimmer {
  0% {
    background-position: 180% 0;
  }
  100% {
    background-position: -20% 0;
  }
}

/* Empty / error states */
.emotion-journal__state {
  margin-top: var(--space-md);
  padding: 20px 12px;
  border: 1px dashed var(--color-outline-variant);
  border-radius: var(--radius-sm);
  background: var(--color-surface2);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
}

.emotion-journal__state--error {
  border-style: solid;
  border-color: color-mix(in srgb, var(--color-error) 35%, var(--color-outline-variant));
  background: color-mix(in srgb, var(--color-error-container) 45%, var(--color-surface));
}

.emotion-journal__state-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  margin-bottom: 4px;
  border-radius: 9999px;
  background: var(--color-surface);
  border: 1px solid var(--color-outline-variant);
  color: var(--color-on-surface-variant);
}

.emotion-journal__state-title {
  font: 600 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.emotion-journal__state-body {
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
  max-width: 34ch;
}

.emotion-journal__state--error .emotion-journal__state-title {
  color: var(--color-error);
}

/* Journal list */
.emotion-journal__list {
  list-style: none;
  margin: var(--space-md) 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
}

.emotion-journal__item {
  padding: 12px 0;
  border-bottom: 1px solid var(--color-divider, var(--color-outline-variant));
  min-width: 0;
}

.emotion-journal__item:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}

.emotion-journal__row-top {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  flex-wrap: wrap;
}

.emotion-journal__time {
  font: 500 10px/14px var(--font-mono, ui-monospace, SFMono-Regular, monospace);
  color: var(--color-on-surface-variant);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  flex: 0 0 auto;
}

.emotion-journal__axis {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  flex: 0 1 auto;
}

.emotion-journal__axis-dot {
  width: 8px;
  height: 8px;
  border-radius: 9999px;
  flex: 0 0 auto;
}

.emotion-journal__axis-label {
  font: 500 12px/16px var(--font-sans);
  color: var(--color-on-surface);
  white-space: nowrap;
}

.emotion-journal__delta {
  margin-left: auto;
  font: 500 11px/16px var(--font-mono, ui-monospace, SFMono-Regular, monospace);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  flex: 0 0 auto;
  padding: 1px 6px;
  border-radius: var(--radius-xs);
  background: var(--color-surface2);
}

.emotion-journal__delta--positive {
  color: var(--color-success, #3a553d);
  background: color-mix(in srgb, var(--color-success-container, #dce8d6) 70%, transparent);
}

.emotion-journal__delta--negative {
  color: var(--color-error);
  background: color-mix(in srgb, var(--color-error-container) 70%, transparent);
}

.emotion-journal__delta--neutral {
  color: var(--color-on-surface-variant);
}

.emotion-journal__reason {
  margin: 6px 0 0;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface);
  display: flex;
  gap: 6px;
  align-items: baseline;
  min-width: 0;
}

.emotion-journal__reason-label {
  flex: 0 0 auto;
  font: 500 11px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.emotion-journal__reason-text {
  min-width: 0;
  overflow-wrap: anywhere;
}

.emotion-journal__meta {
  margin-top: 6px;
  display: flex;
  align-items: baseline;
  gap: 6px;
  flex-wrap: wrap;
  font: 500 10px/14px var(--font-mono, ui-monospace, SFMono-Regular, monospace);
  color: var(--color-on-surface-variant);
}

.emotion-journal__confidence,
.emotion-journal__source {
  min-width: 0;
}

.emotion-journal__meta-sep {
  flex: 0 0 auto;
  color: var(--color-outline);
}

@media (max-width: 420px) {
  .emotion-journal__row-top {
    gap: 6px;
  }

  .emotion-journal__delta {
    margin-left: 0;
  }

  .emotion-journal__reason {
    flex-direction: column;
    gap: 2px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .emotion-journal__skeleton-line {
    animation: none;
  }

  .emotion-journal__toggle-chevron {
    transition: none;
  }
}
</style>
