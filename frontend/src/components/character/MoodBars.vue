<script setup lang="ts">
import { computed, ref } from 'vue'

import type { MoodAxis, MoodValues } from '@/types/mood'

interface MoodAxisMeta {
  key: MoodAxis
  label: string
  colorVar: string
}

const AXES: MoodAxisMeta[] = [
  { key: 'joy', label: 'Радость', colorVar: 'var(--color-mood-joy)' },
  { key: 'anger', label: 'Гнев', colorVar: 'var(--color-mood-anger)' },
  { key: 'sadness', label: 'Грусть', colorVar: 'var(--color-mood-sadness)' },
  { key: 'fear', label: 'Страх', colorVar: 'var(--color-mood-fear)' },
  { key: 'interest', label: 'Интерес', colorVar: 'var(--color-mood-interest)' },
  { key: 'trust', label: 'Доверие', colorVar: 'var(--color-mood-trust)' },
]

const props = defineProps<{
  /** Current mood values in [0, 1] per axis. */
  values?: MoodValues | null
  /** Shows skeleton bars while mood is loading. */
  loading?: boolean
  /**
   * Controlled expanded state. When omitted, the component manages its own state.
   */
  expanded?: boolean
}>()

const emit = defineEmits<{
  'update:expanded': [value: boolean]
}>()

const internalExpanded = ref(true)
const isExpanded = computed(() => props.expanded ?? internalExpanded.value)

function toggleExpanded(): void {
  const next = !isExpanded.value
  internalExpanded.value = next
  emit('update:expanded', next)
}

function clamp01(value: number): number {
  if (!Number.isFinite(value)) return 0
  return Math.min(1, Math.max(0, value))
}

function percentFor(axis: MoodAxis): number {
  const raw = props.values?.[axis]
  if (typeof raw !== 'number') return 0
  return Math.round(clamp01(raw) * 100)
}

function valueText(axis: MoodAxisMeta): string {
  if (props.loading) return '…'
  if (!props.values) return '—'
  return `${percentFor(axis.key)} %`
}

const bars = computed(() =>
  AXES.map((axis) => {
    const pct = percentFor(axis.key)
    return {
      ...axis,
      pct,
      valueText: valueText(axis),
      ariaValueNow: pct,
      ariaValueText: `${axis.label}: ${pct} процентов`,
    }
  }),
)
</script>

<template>
  <section class="mood-bars" aria-label="Эмоциональный фон">
    <div class="mood-bars__header">
      <div class="mood-bars__title-wrap">
        <p class="mood-bars__eyebrow">Фон</p>
        <h3 class="mood-bars__title">Эмоциональный фон</h3>
      </div>
      <button
        type="button"
        class="mood-bars__toggle"
        :aria-expanded="isExpanded"
        aria-controls="mood-bars-body"
        @click="toggleExpanded"
      >
        {{ isExpanded ? 'Скрыть' : 'Показать' }}
      </button>
    </div>

    <div
      id="mood-bars-body"
      class="mood-bars__body"
      :class="{ 'mood-bars__body--collapsed': !isExpanded }"
    >
      <p v-if="!isExpanded" class="mood-bars__collapsed-note">Фон скрыт</p>

      <template v-else>
        <ul class="mood-bars__list" aria-label="Шкалы эмоций">
          <li v-for="bar in bars" :key="bar.key" class="mood-bars__row">
            <div class="mood-bars__row-head">
              <span :id="`mood-bar-label-${bar.key}`" class="mood-bars__label">
                {{ bar.label }}
              </span>
              <span class="mood-bars__value" :class="{ 'mood-bars__value--muted': loading || !values }">
                {{ bar.valueText }}
              </span>
            </div>

            <div
              class="mood-bars__track"
              :class="{ 'mood-bars__track--loading': loading }"
              role="meter"
              :aria-labelledby="`mood-bar-label-${bar.key}`"
              aria-valuemin="0"
              aria-valuemax="100"
              :aria-valuenow="loading || !values ? undefined : bar.ariaValueNow"
              :aria-valuetext="loading ? `${bar.label}: загрузка` : !values ? `${bar.label}: нет данных` : bar.ariaValueText"
            >
              <span
                v-if="!loading"
                class="mood-bars__fill"
                :style="{ width: `${values ? bar.pct : 0}%`, backgroundColor: bar.colorVar }"
              />
              <span v-else class="mood-bars__skeleton" aria-hidden="true" />
            </div>
          </li>
        </ul>

        <div class="mood-bars__notes" aria-label="Пояснения">
          <p class="mood-bars__note">
            <span class="mood-bars__note-dot" style="--dot-color: var(--color-mood-interest)" aria-hidden="true" />
            <span>интерес → инициатива</span>
          </p>
          <p class="mood-bars__note">
            <span class="mood-bars__note-dot" style="--dot-color: var(--color-mood-trust)" aria-hidden="true" />
            <span>доверие растёт медленно</span>
          </p>
        </div>
      </template>
    </div>
  </section>
</template>

<style scoped>
.mood-bars {
  min-width: 0;
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.mood-bars__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.mood-bars__title-wrap {
  min-width: 0;
}

.mood-bars__eyebrow {
  margin: 0 0 2px;
  font: 500 10px/14px var(--font-sans);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.mood-bars__title {
  margin: 0;
  font: 600 16px/22px var(--font-heading);
  color: var(--color-on-surface);
}

.mood-bars__toggle {
  flex: 0 0 auto;
  min-height: 44px;
  padding: 8px 8px;
  border: 0;
  border-radius: var(--radius-xs);
  background: transparent;
  color: var(--color-primary);
  font: 500 12px/16px var(--font-sans);
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 2px;
}

.mood-bars__toggle:hover {
  background: color-mix(in srgb, var(--color-primary) 8%, transparent);
}

.mood-bars__toggle:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.mood-bars__body {
  margin-top: var(--space-md);
}

.mood-bars__body--collapsed {
  margin-top: var(--space-sm);
}

.mood-bars__collapsed-note {
  margin: 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.mood-bars__list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.mood-bars__row {
  min-width: 0;
}

.mood-bars__row-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-sm);
  margin-bottom: 4px;
}

.mood-bars__label {
  font: 500 12px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.mood-bars__value {
  flex: 0 0 auto;
  font: 500 10px/14px var(--font-mono, ui-monospace, SFMono-Regular, monospace);
  font-variant-numeric: tabular-nums;
  color: var(--color-on-surface);
  min-width: 32px;
  text-align: right;
}

.mood-bars__value--muted {
  color: var(--color-on-surface-variant);
}

.mood-bars__track {
  position: relative;
  width: 100%;
  height: 6px;
  border-radius: var(--radius-full);
  background: var(--color-mood-track);
  overflow: hidden;
}

.mood-bars__fill {
  display: block;
  height: 100%;
  min-width: 0;
  border-radius: inherit;
  transition: width 300ms var(--ease-standard, ease);
}

.mood-bars__track--loading {
  background: var(--color-skeleton, var(--color-surface-variant));
}

.mood-bars__skeleton {
  display: block;
  width: 100%;
  height: 100%;
  background: linear-gradient(
    90deg,
    var(--color-skeleton, #efe7d8) 0%,
    var(--color-skeleton-highlight, #fffcf6) 50%,
    var(--color-skeleton, #efe7d8) 100%
  );
  background-size: 200% 100%;
  animation: mood-bars-shimmer 1.6s linear infinite;
}

.mood-bars__notes {
  margin-top: var(--space-md);
  padding-top: var(--space-sm);
  border-top: 1px solid var(--color-divider);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.mood-bars__note {
  margin: 0;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.mood-bars__note-dot {
  flex: 0 0 auto;
  width: 6px;
  height: 6px;
  margin-top: 6px;
  border-radius: 50%;
  background: var(--dot-color, var(--color-on-surface-variant));
}

@keyframes mood-bars-shimmer {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .mood-bars__fill {
    transition: none;
  }

  .mood-bars__skeleton {
    animation: none;
  }
}
</style>
