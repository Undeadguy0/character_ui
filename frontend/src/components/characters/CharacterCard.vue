<script setup lang="ts">
import { computed, ref } from 'vue'

import type { Character } from '@/types/character'

const props = withDefaults(
  defineProps<{
    character: Character
    selected?: boolean
  }>(),
  {
    selected: false,
  },
)

const emit = defineEmits<{
  select: [characterId: string]
  edit: [character: Character]
  delete: [characterId: string]
}>()

const confirmDeleteOpen = ref(false)

const locationLabel = computed(() => {
  const parts = [props.character.city?.trim(), props.character.country?.trim()].filter(
    (value): value is string => Boolean(value),
  )
  return parts.join(', ')
})

const friendsLabel = computed(() => {
  const count = props.character.friends?.length ?? 0
  if (count === 0) return 'Нет друзей'
  if (count === 1) return '1 друг'
  if (count >= 2 && count <= 4) return `${count} друга`
  return `${count} друзей`
})

const rolePreview = computed(() => {
  const value = props.character.system_prompt?.trim() || ''
  if (!value) return 'Роль не задана'
  return value.length > 120 ? `${value.slice(0, 117).trimEnd()}…` : value
})

const backstoryPreview = computed(() => {
  const value = props.character.backstory?.trim() || ''
  if (!value) return null
  return value.length > 140 ? `${value.slice(0, 137).trimEnd()}…` : value
})

function onSelect(): void {
  emit('select', props.character.id)
}

function onEdit(): void {
  confirmDeleteOpen.value = false
  emit('edit', props.character)
}

function onDeleteAsk(): void {
  confirmDeleteOpen.value = true
}

function onDeleteCancel(): void {
  confirmDeleteOpen.value = false
}

function onDeleteConfirm(): void {
  confirmDeleteOpen.value = false
  emit('delete', props.character.id)
}
</script>

<template>
  <article
    class="character-card"
    :class="{ 'character-card--selected': selected }"
    :aria-label="`Персонаж ${character.name}`"
  >
    <button
      type="button"
      class="character-card__select"
      :aria-pressed="selected"
      :aria-label="selected ? `${character.name} выбран` : `Выбрать персонажа ${character.name}`"
      @click="onSelect"
    >
      <div class="character-card__top">
        <div class="character-card__avatar" aria-hidden="true">
          <span class="character-card__avatar-initial">
            {{ (character.name.trim().charAt(0) || '?').toUpperCase() }}
          </span>
        </div>

        <div class="character-card__heading">
          <div class="character-card__title-row">
            <h3 class="character-card__name">{{ character.name }}</h3>
            <span v-if="selected" class="character-card__badge">Выбран</span>
          </div>
          <p class="character-card__meta">
            <span v-if="locationLabel">{{ locationLabel }}</span>
            <span v-else class="character-card__meta-muted">Место не указано</span>
            <span class="character-card__meta-dot" aria-hidden="true">•</span>
            <span>{{ friendsLabel }}</span>
          </p>
        </div>
      </div>

      <p class="character-card__role">{{ rolePreview }}</p>
      <p v-if="backstoryPreview" class="character-card__backstory">{{ backstoryPreview }}</p>
    </button>

    <div class="character-card__actions" aria-label="Действия с персонажем">
      <button
        type="button"
        class="character-card__action"
        :aria-label="`Редактировать ${character.name}`"
        @click="onEdit"
      >
        Редактировать
      </button>
      <button
        type="button"
        class="character-card__action character-card__action--danger"
        :aria-label="`Удалить ${character.name}`"
        :aria-expanded="confirmDeleteOpen"
        @click="onDeleteAsk"
      >
        Удалить
      </button>
    </div>

    <div
      v-if="confirmDeleteOpen"
      class="character-card__confirm"
      role="alertdialog"
      aria-live="polite"
      :aria-label="`Подтверждение удаления ${character.name}`"
    >
      <p class="character-card__confirm-text">
        Удалить персонажа «{{ character.name }}»? Чаты и данные этого персонажа станут недоступны.
      </p>
      <div class="character-card__confirm-actions">
        <button
          type="button"
          class="character-card__action character-card__action--danger-solid"
          @click="onDeleteConfirm"
        >
          Удалить
        </button>
        <button type="button" class="character-card__action" @click="onDeleteCancel">
          Отмена
        </button>
      </div>
    </div>
  </article>
</template>

<style scoped>
.character-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface-container-lowest);
  color: var(--color-on-surface);
  box-shadow: 0 1px 0 color-mix(in srgb, var(--color-on-surface) 4%, transparent);
  transition:
    border-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    background-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    box-shadow var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.character-card:hover {
  border-color: color-mix(in srgb, var(--color-primary) 35%, var(--color-outline-variant));
}

.character-card--selected {
  border-color: var(--color-primary);
  background: color-mix(in srgb, var(--color-primary-container) 35%, var(--color-surface-container-lowest));
  box-shadow: 0 0 0 1px color-mix(in srgb, var(--color-primary) 25%, transparent);
}

.character-card__select {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  width: 100%;
  min-width: 0;
  padding: 0;
  border: 0;
  background: transparent;
  color: inherit;
  text-align: left;
  cursor: pointer;
}

.character-card__select:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 4px;
  border-radius: var(--radius-sm);
}

.character-card__top {
  display: flex;
  align-items: flex-start;
  gap: var(--space-md);
  min-width: 0;
}

.character-card__avatar {
  width: 48px;
  height: 48px;
  flex: 0 0 48px;
  display: grid;
  place-items: center;
  border-radius: 9999px;
  border: 1px solid var(--color-fiction-line);
  background:
    radial-gradient(
      circle at 30% 28%,
      color-mix(in srgb, var(--color-fiction-bg) 55%, #fff 45%),
      transparent 58%
    ),
    linear-gradient(
      180deg,
      color-mix(in srgb, var(--color-primary-container) 65%, var(--color-fiction-bg)),
      var(--color-fiction-bg)
    );
  color: var(--color-on-primary-container);
}

.character-card__avatar-initial {
  font: 600 20px/1 var(--font-heading);
}

.character-card__heading {
  min-width: 0;
  flex: 1;
}

.character-card__title-row {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  min-width: 0;
}

.character-card__name {
  margin: 0;
  min-width: 0;
  font: 600 18px/24px var(--font-heading);
  color: var(--color-on-surface);
  overflow-wrap: anywhere;
}

.character-card__badge {
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid color-mix(in srgb, var(--color-primary) 30%, transparent);
  background: var(--color-primary-container);
  color: var(--color-on-primary-container);
  font: 500 11px/16px var(--font-sans);
  letter-spacing: 0.01em;
}

.character-card__meta {
  margin: 4px 0 0;
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 6px;
  font: 400 13px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-card__meta-muted {
  color: color-mix(in srgb, var(--color-on-surface-variant) 80%, transparent);
}

.character-card__meta-dot {
  color: var(--color-outline);
}

.character-card__role {
  margin: 0;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface);
  overflow-wrap: anywhere;
}

.character-card__backstory {
  margin: 0;
  padding-top: var(--space-xs);
  border-top: 1px dashed var(--color-paper-rule);
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
  overflow-wrap: anywhere;
}

.character-card__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  padding-top: var(--space-xs);
}

.character-card__action {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 36px;
  padding: 7px 14px;
  border: 1px solid var(--color-outline-variant);
  border-radius: 999px;
  background: transparent;
  color: var(--color-on-surface);
  font: 500 13px/18px var(--font-sans);
  cursor: pointer;
  transition:
    background-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    border-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    color var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.character-card__action:hover {
  background: color-mix(in srgb, var(--color-on-surface) 5%, transparent);
}

.character-card__action:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.character-card__action--danger {
  color: var(--color-error);
  border-color: color-mix(in srgb, var(--color-error) 35%, var(--color-outline-variant));
}

.character-card__action--danger:hover {
  background: var(--color-error-container);
}

.character-card__action--danger-solid {
  border-color: var(--color-error);
  background: var(--color-error-container);
  color: var(--color-on-error-container);
}

.character-card__action--danger-solid:hover {
  background: color-mix(in srgb, var(--color-error) 12%, var(--color-error-container));
}

.character-card__confirm {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-md);
  border: 1px solid color-mix(in srgb, var(--color-error) 35%, var(--color-outline-variant));
  border-radius: var(--radius-sm);
  background: color-mix(in srgb, var(--color-error-container) 55%, var(--color-surface));
}

.character-card__confirm-text {
  margin: 0;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.character-card__confirm-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
}

@media (max-width: 640px) {
  .character-card {
    padding: var(--space-sm) var(--space-md);
  }

  .character-card__top {
    gap: var(--space-sm);
  }

  .character-card__avatar {
    width: 42px;
    height: 42px;
    flex-basis: 42px;
  }
}
</style>
