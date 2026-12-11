<script setup lang="ts">
import { computed } from 'vue'

import MoodBars from '@/components/character/MoodBars.vue'
import { useCharactersStore } from '@/stores/characters'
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

const charactersStore = useCharactersStore()
const moodStore = useMoodStore()

const selectedCharacter = computed(() => charactersStore.selectedCharacter)

const characterInitial = computed(() => {
  const name = selectedCharacter.value?.name?.trim()
  if (!name) return '?'
  return Array.from(name)[0]?.toUpperCase() ?? '?'
})

const characterLocation = computed(() => {
  const character = selectedCharacter.value
  if (!character) return ''
  const parts = [character.city, character.country]
    .map((value) => value?.trim())
    .filter((value): value is string => Boolean(value))
  return parts.join(', ')
})

const characterMeta = computed(() => {
  if (characterLocation.value) return characterLocation.value
  return 'Профиль персонажа'
})

const avatarAriaLabel = computed(() => {
  const character = selectedCharacter.value
  if (!character) return 'Персонаж не выбран'
  if (characterLocation.value) return `${character.name}, ${characterLocation.value}`
  return character.name
})

const backstoryText = computed(() => selectedCharacter.value?.backstory?.trim() || '')
const loreText = computed(() => selectedCharacter.value?.lore?.trim() || '')

const friends = computed(() => selectedCharacter.value?.friends ?? [])

function formatFriendDetails(relationship: string, notes: string): string {
  const parts = [relationship.trim(), notes.trim()].filter((value) => value.length > 0)
  return parts.join(' · ')
}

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
  if (!selectedCharacter.value) return 'Выберите персонажа, чтобы увидеть настроение.'
  if (moodStore.isLoading && !moodStore.mood) return 'Загружаю настроение…'
  if (moodStore.error && !moodStore.mood) return 'Настроение пока недоступно'
  if (!moodStore.mood) return 'Настроение появится после первого разговора'
  return null
})

const statusTone = computed<'loading' | 'error' | 'empty' | null>(() => {
  if (!selectedCharacter.value) return 'empty'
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
    <template v-if="selectedCharacter">
      <header class="character-panel__header">
        <div
          class="character-panel__avatar"
          role="img"
          :aria-label="avatarAriaLabel"
        >
          <span class="character-panel__avatar-initial" aria-hidden="true">
            {{ characterInitial }}
          </span>
        </div>

        <div class="character-panel__identity">
          <p class="character-panel__eyebrow">Персонаж</p>
          <h1 class="character-panel__name">{{ selectedCharacter.name }}</h1>
          <p class="character-panel__meta">{{ characterMeta }}</p>
        </div>
      </header>

      <div class="character-panel__details" aria-label="Данные персонажа">
        <div class="character-panel__detail-block">
          <p class="character-panel__section-label">Биография</p>
          <p v-if="backstoryText" class="character-panel__detail-text">{{ backstoryText }}</p>
          <p v-else class="character-panel__detail-empty">Биография пока не заполнена.</p>
        </div>

        <div class="character-panel__detail-block">
          <p class="character-panel__section-label">Лор</p>
          <p v-if="loreText" class="character-panel__detail-text">{{ loreText }}</p>
          <p v-else class="character-panel__detail-empty">Лор пока не заполнен.</p>
        </div>

        <div class="character-panel__detail-block">
          <p class="character-panel__section-label">Город и страна</p>
          <p v-if="characterLocation" class="character-panel__detail-text">{{ characterLocation }}</p>
          <p v-else class="character-panel__detail-empty">Место не указано.</p>
        </div>

        <div class="character-panel__detail-block">
          <p class="character-panel__section-label">Друзья и связи</p>
          <ul v-if="friends.length > 0" class="character-panel__friends">
            <li
              v-for="friend in friends"
              :key="friend.id || `${friend.name}-${friend.relationship}`"
              class="character-panel__friend"
            >
              <span class="character-panel__friend-name">{{ friend.name }}</span>
              <span
                v-if="formatFriendDetails(friend.relationship, friend.notes)"
                class="character-panel__friend-meta"
              >
                {{ formatFriendDetails(friend.relationship, friend.notes) }}
              </span>
            </li>
          </ul>
          <p v-else class="character-panel__detail-empty">Связи пока не добавлены.</p>
        </div>
      </div>
    </template>

    <div v-else class="character-panel__empty-state" role="status" aria-live="polite">
      <p class="character-panel__eyebrow">Персонаж</p>
      <h1 class="character-panel__name">Персонаж не выбран</h1>
      <p class="character-panel__empty-text">
        Выберите персонажа из списка, чтобы увидеть его профиль, настроение и историю.
      </p>
    </div>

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
    radial-gradient(circle at 35% 30%, rgba(255, 255, 255, 0.95), rgba(255, 255, 255, 0) 42%),
    linear-gradient(160deg, #f6ead7 0%, #ead7bd 45%, #d8c3a4 100%);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.35) inset;
  display: grid;
  place-items: center;
}

.character-panel__avatar-initial {
  font-family: var(--font-display, Georgia, 'Times New Roman', serif);
  font-size: 44px;
  line-height: 1;
  color: #5c4527;
  transform: translateY(-1px);
}

.character-panel__identity {
  min-width: 0;
}

.character-panel__eyebrow {
  margin: 0 0 4px;
  font-size: 12px;
  line-height: 1.2;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--color-on-surface-muted);
}

.character-panel__name {
  margin: 0;
  font-family: var(--font-display, Georgia, 'Times New Roman', serif);
  font-size: 40px;
  line-height: 1;
  font-weight: 600;
  color: var(--color-on-surface);
  letter-spacing: -0.01em;
}

.character-panel__meta {
  margin: 8px 0 0;
  font-size: 15px;
  line-height: 1.45;
  color: var(--color-on-surface-muted);
}

.character-panel__details {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 14px 14px 12px;
  border: 1px solid var(--color-border);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.35);
}

.character-panel__detail-block {
  min-width: 0;
}

.character-panel__detail-block + .character-panel__detail-block {
  padding-top: 10px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
}

.character-panel__detail-text {
  margin: 6px 0 0;
  font-size: 14px;
  line-height: 1.55;
  color: var(--color-on-surface);
  white-space: pre-wrap;
  word-break: break-word;
}

.character-panel__detail-empty {
  margin: 6px 0 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--color-on-surface-muted);
}

.character-panel__friends {
  list-style: none;
  margin: 8px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.character-panel__friend {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.character-panel__friend-name {
  font-size: 14px;
  line-height: 1.4;
  font-weight: 600;
  color: var(--color-on-surface);
  word-break: break-word;
}

.character-panel__friend-meta {
  font-size: 12px;
  line-height: 1.45;
  color: var(--color-on-surface-muted);
  word-break: break-word;
}

.character-panel__empty-state {
  padding: 18px 16px;
  border: 1px dashed var(--color-border);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.28);
}

.character-panel__empty-text {
  margin: 10px 0 0;
  font-size: 14px;
  line-height: 1.55;
  color: var(--color-on-surface-muted);
}

.character-panel__mood {
  padding: 14px 14px 12px;
  border: 1px solid var(--color-border);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.35);
}

.character-panel__mood-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.character-panel__section-label {
  margin: 0;
  font-size: 13px;
  line-height: 1.2;
  font-weight: 600;
  color: var(--color-on-surface);
}

.character-panel__mood-caption {
  margin: 0;
  font-size: 12px;
  line-height: 1.2;
  color: var(--color-on-surface-muted);
}

.character-panel__mood-main {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.character-panel__mood-emoji {
  font-size: 24px;
  line-height: 1;
  margin-top: 2px;
  flex: 0 0 auto;
}

.character-panel__mood-text {
  min-width: 0;
  flex: 1 1 auto;
}

.character-panel__mood-label {
  margin: 0;
  font-size: 16px;
  line-height: 1.35;
  color: var(--color-on-surface);
  font-weight: 500;
}

.character-panel__mood-value {
  margin: 4px 0 0;
  display: flex;
  align-items: baseline;
  gap: 6px;
  color: var(--color-on-surface-muted);
}

.character-panel__mood-value-number {
  font-size: 14px;
  line-height: 1.2;
  font-weight: 600;
  color: var(--color-on-surface);
  font-variant-numeric: tabular-nums;
}

.character-panel__mood-value-hint {
  font-size: 12px;
  line-height: 1.2;
}

.character-panel__track {
  margin-top: 12px;
  width: 100%;
  height: 8px;
  border-radius: 9999px;
  background: rgba(92, 69, 39, 0.12);
  overflow: hidden;
}

.character-panel__track-fill {
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #d8b46a 0%, #b88746 100%);
  transition: width 180ms ease;
}

.character-panel__status {
  margin: 0;
  padding: 10px 0 2px;
  font-size: 14px;
  line-height: 1.5;
  color: var(--color-on-surface-muted);
}

.character-panel__status--loading {
  color: var(--color-on-surface-muted);
}

.character-panel__status--error {
  color: #8a4b3a;
}

.character-panel__background {
  padding: 12px 14px;
  border: 1px solid var(--color-border);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.24);
}

.character-panel__background-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.character-panel__background-toggle {
  appearance: none;
  border: 1px solid var(--color-border);
  border-radius: 9999px;
  background: rgba(255, 255, 255, 0.55);
  color: var(--color-on-surface);
  font: inherit;
  font-size: 12px;
  line-height: 1.2;
  padding: 6px 10px;
  cursor: pointer;
  white-space: nowrap;
}

.character-panel__background-toggle:hover {
  background: rgba(255, 255, 255, 0.8);
}

.character-panel__background-toggle:focus-visible {
  outline: 2px solid rgba(184, 135, 70, 0.45);
  outline-offset: 2px;
}

.character-panel__background-note {
  margin: 8px 0 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--color-on-surface-muted);
}

.character-panel__background-body {
  margin-top: 10px;
}

.character-panel__background-body--hidden {
  margin-top: 8px;
}

.character-panel__background-collapsed {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--color-on-surface-muted);
}

.character-panel__note {
  margin: 0;
  padding-top: 2px;
  font-size: 12px;
  line-height: 1.55;
  color: var(--color-on-surface-muted);
}

@media (max-width: 720px) {
  .character-panel {
    padding: 16px;
    gap: 16px;
  }

  .character-panel__avatar {
    width: 88px;
    height: 88px;
    flex-basis: 88px;
  }

  .character-panel__avatar-initial {
    font-size: 36px;
  }

  .character-panel__name {
    font-size: 34px;
  }
}

@media (max-width: 420px) {
  .character-panel__header {
    align-items: flex-start;
  }

  .character-panel__mood-head {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }

  .character-panel__background-head {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
