<script setup lang="ts">
import { computed } from 'vue'

import MoodBars from '@/components/character/MoodBars.vue'
import { useMoodStore } from '@/stores/mood'
import type { MoodAxis, MoodValues } from '@/types/mood'

type MoodSummary = {
  emoji: string
  label: string
  percent: number
}

type AxisSummary = {
  axis: MoodAxis
  value: number
}

const AXIS_ORDER: MoodAxis[] = ['joy', 'anger', 'sadness', 'fear', 'interest', 'trust']

const AXIS_DESCRIPTORS: Record<
  MoodAxis,
  { emoji: string; soft: string; mid: string; strong: string }
> = {
  joy: { emoji: '🌤', soft: 'лёгкая радость', mid: 'спокойная радость', strong: 'яркая радость' },
  anger: {
    emoji: '⛈',
    soft: 'лёгкое раздражение',
    mid: 'заметное раздражение',
    strong: 'сильное раздражение',
  },
  sadness: { emoji: '🌧', soft: 'лёгкая грусть', mid: 'тихая грусть', strong: 'глубокая грусть' },
  fear: { emoji: '🌫', soft: 'лёгкая тревога', mid: 'тревога', strong: 'сильная тревога' },
  interest: { emoji: '✨', soft: 'тихий интерес', mid: 'живой интерес', strong: 'сильный интерес' },
  trust: {
    emoji: '☀️',
    soft: 'осторожное доверие',
    mid: 'спокойное доверие',
    strong: 'глубокое доверие',
  },
}

const moodStore = useMoodStore()

function clamp01(value: number): number {
  if (!Number.isFinite(value)) return 0
  return Math.min(1, Math.max(0, value))
}

function axisValue(values: MoodValues, axis: MoodAxis): number {
  return clamp01(values[axis])
}

function dominantAxis(values: MoodValues): AxisSummary {
  let best: AxisSummary = { axis: 'joy', value: axisValue(values, 'joy') }

  for (const axis of AXIS_ORDER) {
    const value = axisValue(values, axis)
    if (value > best.value) {
      best = { axis, value }
    }
  }

  return best
}

function describeMood(values: MoodValues): MoodSummary {
  const dominant = dominantAxis(values)
  const percent = Math.round(dominant.value * 100)
  const descriptor = AXIS_DESCRIPTORS[dominant.axis]

  if (dominant.value < 0.15) {
    return { emoji: '😌', label: 'спокойное состояние', percent }
  }

  let label = descriptor.mid
  if (dominant.value < 0.34) {
    label = descriptor.soft
  } else if (dominant.value >= 0.67) {
    label = descriptor.strong
  }

  return { emoji: descriptor.emoji, label, percent }
}

const moodSummary = computed<MoodSummary | null>(() => {
  if (!moodStore.mood) return null
  return describeMood(moodStore.mood.values)
})

const moodPercentText = computed(() => {
  if (!moodSummary.value) return '—'
  return `${moodSummary.value.percent} %`
})

const moodFillWidth = computed(() => {
  if (!moodSummary.value) return '0%'
  return `${moodSummary.value.percent}%`
})

const statusText = computed(() => {
  if (moodStore.isLoading && !moodStore.mood) return 'Загружаю настроение…'
  if (moodStore.error && !moodStore.mood) return 'Настроение пока недоступно'
  if (!moodStore.mood) return 'Настроение появится после первого разговора'
  return null
})

const statusTone = computed<'loading' | 'error' | 'empty' | null>(() => {
  if (moodStore.isLoading && !moodStore.mood) return 'loading'
  if (moodStore.error && !moodStore.mood) return 'error'
  if (!moodStore.mood) return 'empty'
  return null
})

const moodValues = computed(() => moodStore.mood?.values ?? null)
const moodIsLoading = computed(() => moodStore.isLoading && !moodStore.mood)
const backgroundVisible = computed({
  get: () => moodStore.isBackgroundVisible,
  set: (value: boolean) => {
    moodStore.isBackgroundVisible = value
  },
})

function toggleBackground(): void {
  moodStore.toggleBackground()
}
</script>

<template>
  <section class="character-panel" aria-label="Панель персонажа">
    <header class="character-panel__header">
      <div
        class="character-panel__avatar"
        role="img"
        aria-label="Мира, библиотекарь из Калининграда"
      >
        <span class="character-panel__avatar-initial" aria-hidden="true">М</span>
      </div>

      <div class="character-panel__identity">
        <p class="character-panel__eyebrow">Персонаж</p>
        <h1 class="character-panel__name">Мира</h1>
        <p class="character-panel__meta">библиотекарь из Калининграда</p>
      </div>
    </header>

    <div class="character-panel__mood" aria-labelledby="mood-summary-title">
      <div class="character-panel__mood-head">
        <p id="mood-summary-title" class="character-panel__section-label">Сейчас</p>
        <p class="character-panel__mood-caption">настроение</p>
      </div>

      <div v-if="moodSummary" class="character-panel__mood-body">
        <div class="character-panel__mood-main">
          <span class="character-panel__mood-emoji" aria-hidden="true">{{ moodSummary.emoji }}</span>
          <div class="character-panel__mood-text">
            <p class="character-panel__mood-label">{{ moodSummary.label }}</p>
            <p class="character-panel__mood-value">
              <span class="character-panel__mood-value-number">{{ moodPercentText }}</span>
              <span class="character-panel__mood-value-hint">уровень</span>
            </p>
          </div>
        </div>

        <div
          class="character-panel__track"
          role="meter"
          aria-label="Уровень настроения"
          :aria-valuenow="moodSummary.percent"
          aria-valuemin="0"
          aria-valuemax="100"
          :aria-valuetext="`${moodSummary.label}, ${moodSummary.percent} процентов`"
        >
          <div class="character-panel__track-fill" :style="{ width: moodFillWidth }" />
        </div>
      </div>

      <p
        v-else
        class="character-panel__status"
        :class="{
          'character-panel__status--loading': statusTone === 'loading',
          'character-panel__status--error': statusTone === 'error',
        }"
        role="status"
        aria-live="polite"
      >
        {{ statusText }}
      </p>
    </div>

    <div class="character-panel__background">
      <div class="character-panel__background-head">
        <p class="character-panel__section-label">Эмоциональный фон</p>
        <button
          type="button"
          class="character-panel__background-toggle"
          :aria-pressed="backgroundVisible"
          :aria-expanded="backgroundVisible"
          aria-controls="character-panel-mood-bars"
          @click="toggleBackground"
        >
          {{ backgroundVisible ? 'Скрыть фон' : 'Показать фон' }}
        </button>
      </div>
      <p class="character-panel__background-note">
        Фон не мешает чату: его можно скрыть или открыть в любой момент.
      </p>

      <div
        id="character-panel-mood-bars"
        class="character-panel__background-body"
        :class="{ 'character-panel__background-body--hidden': !backgroundVisible }"
      >
        <MoodBars
          v-if="backgroundVisible"
          :values="moodValues"
          :loading="moodIsLoading"
          :expanded="backgroundVisible"
          @update:expanded="backgroundVisible = $event"
        />
        <p v-else class="character-panel__background-collapsed" aria-live="polite">
          Эмоциональный фон скрыт. Чат остаётся доступным.
        </p>
      </div>
    </div>

    <slot name="journal" />

    <p class="character-panel__note">
      Настроение меняется во время разговора и сохраняется после обновления страницы.
    </p>
  </section>
</template>

<style scoped>
.character-panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  padding: var(--space-panel-padding, 20px);
  background: var(--color-surface);
  color: var(--color-on-surface);
  min-width: 0;
}

.character-panel__header {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  min-width: 0;
}

.character-panel__avatar {
  width: 104px;
  height: 104px;
  flex: 0 0 104px;
  border-radius: 9999px;
  border: 1px solid var(--color-fiction-line, #c79a4c);
  background:
    radial-gradient(circle at 35% 30%, var(--color-primary-container) 0%, transparent 58%),
    linear-gradient(180deg, var(--color-surface-container-high) 0%, var(--color-surface2) 100%);
  color: var(--color-primary);
  display: grid;
  place-items: center;
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--color-surface) 70%, transparent);
}

.character-panel__avatar-initial {
  font: 600 40px/1 var(--font-heading);
  letter-spacing: -0.02em;
}

.character-panel__identity {
  min-width: 0;
}

.character-panel__eyebrow {
  margin: 0 0 4px;
  font: 500 10px/14px var(--font-mono);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.character-panel__name {
  margin: 0;
  font: 600 28px/34px var(--font-heading);
  letter-spacing: -0.02em;
  color: var(--color-on-surface);
}

.character-panel__meta {
  margin: 4px 0 0;
  font: 400 13px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-panel__mood {
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
}

.character-panel__mood-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-sm);
  margin-bottom: var(--space-sm);
}

.character-panel__section-label {
  margin: 0;
  font: 600 11px/16px var(--font-sans);
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.character-panel__mood-caption {
  margin: 0;
  font: 500 10px/14px var(--font-mono);
  letter-spacing: 0.04em;
  color: var(--color-on-surface-variant);
}

.character-panel__mood-body {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.character-panel__mood-main {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  min-width: 0;
}

.character-panel__mood-emoji {
  flex: 0 0 auto;
  font-size: 32px;
  line-height: 1;
  margin-top: 2px;
}

.character-panel__mood-text {
  min-width: 0;
  flex: 1;
}

.character-panel__mood-label {
  margin: 0;
  font: 600 16px/24px var(--font-sans);
  color: var(--color-on-surface);
  text-wrap: pretty;
}

.character-panel__mood-value {
  margin: 2px 0 0;
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.character-panel__mood-value-number {
  font: 600 24px/28px var(--font-heading);
  letter-spacing: -0.01em;
  color: var(--color-primary);
}

.character-panel__mood-value-hint {
  font: 400 12px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-panel__track {
  width: 100%;
  height: 6px;
  border-radius: 9999px;
  background: var(--color-mood-track);
  overflow: hidden;
}

.character-panel__track-fill {
  height: 100%;
  min-width: 0;
  border-radius: inherit;
  background: linear-gradient(
    90deg,
    var(--color-fiction-line, #c79a4c) 0%,
    var(--color-primary) 100%
  );
  transition: width var(--duration-medium1, 250ms) var(--ease-standard, ease);
}

.character-panel__status {
  margin: 0;
  padding: 10px 0 2px;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-panel__status--loading {
  color: var(--color-on-surface-variant);
}

.character-panel__status--error {
  color: var(--color-error);
}

.character-panel__background {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.character-panel__background-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-sm);
}

.character-panel__background-toggle {
  flex: 0 0 auto;
  min-height: 44px;
  padding: 8px 10px;
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-primary);
  font: 500 12px/16px var(--font-sans);
  cursor: pointer;
  white-space: nowrap;
}

.character-panel__background-toggle:hover {
  background: color-mix(in srgb, var(--color-primary) 8%, transparent);
}

.character-panel__background-toggle:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.character-panel__background-note {
  margin: 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-panel__background-body {
  min-width: 0;
}

.character-panel__background-body--hidden {
  padding: 0;
}

.character-panel__background-collapsed {
  margin: 0;
  padding: var(--space-sm) 0 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-panel__note {
  margin: 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

@media (max-width: 719px) {
  .character-panel {
    padding: var(--space-lg);
    gap: var(--space-md);
  }

  .character-panel__avatar {
    width: 76px;
    height: 76px;
    flex-basis: 76px;
  }

  .character-panel__avatar-initial {
    font-size: 30px;
  }

  .character-panel__name {
    font-size: 24px;
    line-height: 32px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .character-panel__track-fill {
    transition: none;
  }
}
</style>
