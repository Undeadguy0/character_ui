<script setup lang="ts">
import { computed } from 'vue'

import CharacterCard from './CharacterCard.vue'
import type { Character } from '@/types/character'

const props = withDefaults(
  defineProps<{
    characters: Character[]
    selectedCharacterId?: string | null
    loading?: boolean
    error?: string | null
  }>(),
  {
    selectedCharacterId: null,
    loading: false,
    error: null,
  },
)

const emit = defineEmits<{
  select: [characterId: string]
  create: []
  edit: [character: Character]
  delete: [characterId: string]
  retry: []
}>()

const hasCharacters = computed(() => props.characters.length > 0)
const showEmptyState = computed(() => !props.loading && !props.error && !hasCharacters.value)

const countLabel = computed(() => {
  const count = props.characters.length
  if (count === 0) return 'Пока нет персонажей'
  if (count === 1) return '1 персонаж'
  if (count >= 2 && count <= 4) return `${count} персонажа`
  return `${count} персонажей`
})

function onCreate(): void {
  emit('create')
}

function onRetry(): void {
  emit('retry')
}

function onSelect(characterId: string): void {
  emit('select', characterId)
}

function onEdit(character: Character): void {
  emit('edit', character)
}

function onDelete(characterId: string): void {
  emit('delete', characterId)
}
</script>

<template>
  <section class="character-list" aria-labelledby="character-list-title">
    <header class="character-list__header">
      <div class="character-list__heading">
        <p class="character-list__eyebrow">Персонажи</p>
        <h2 id="character-list-title" class="character-list__title">Ваши собеседники</h2>
        <p class="character-list__subtitle">
          Выберите персонажа для разговора или создайте нового.
        </p>
      </div>

      <div class="character-list__header-actions">
        <p class="character-list__count" aria-live="polite">{{ countLabel }}</p>
        <button type="button" class="character-list__button character-list__button--primary" @click="onCreate">
          Создать персонажа
        </button>
      </div>
    </header>

    <div v-if="error" class="character-list__error" role="alert">
      <div class="character-list__error-copy">
        <p class="character-list__error-title">Не удалось загрузить персонажей</p>
        <p class="character-list__error-message">{{ error }}</p>
      </div>
      <button type="button" class="character-list__button character-list__button--ghost" @click="onRetry">
        Повторить
      </button>
    </div>

    <div v-if="loading" class="character-list__loading" role="status" aria-live="polite">
      <span class="character-list__spinner" aria-hidden="true"></span>
      <span>Загружаю персонажей…</span>
    </div>

    <div v-else-if="showEmptyState" class="character-list__empty">
      <div class="character-list__empty-icon" aria-hidden="true">
        <span class="character-list__empty-icon-text">✦</span>
      </div>
      <p class="character-list__empty-title">Пока нет ни одного персонажа</p>
      <p class="character-list__empty-text">
        Создайте первого персонажа, чтобы начать разговор. Его имя, история и место будут сохранены.
      </p>
      <button type="button" class="character-list__button character-list__button--primary" @click="onCreate">
        Создать персонажа
      </button>
    </div>

    <ul v-else class="character-list__items" aria-label="Список персонажей">
      <li v-for="character in characters" :key="character.id" class="character-list__item">
        <CharacterCard
          :character="character"
          :selected="character.id === selectedCharacterId"
          @select="onSelect"
          @edit="onEdit"
          @delete="onDelete"
        />
      </li>
    </ul>
  </section>
</template>

<style scoped>
.character-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  min-width: 0;
}

.character-list__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-lg);
  padding-bottom: var(--space-md);
  border-bottom: 1px solid var(--color-divider);
}

.character-list__heading {
  min-width: 0;
}

.character-list__eyebrow {
  margin: 0 0 4px;
  font: 500 12px/16px var(--font-sans);
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.character-list__title {
  margin: 0;
  font: 600 24px/32px var(--font-heading);
  color: var(--color-on-surface);
}

.character-list__subtitle {
  margin: 6px 0 0;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-list__header-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: var(--space-sm);
  flex: 0 0 auto;
}

.character-list__count {
  margin: 0;
  font: 400 13px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-list__error {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  padding: var(--space-md);
  border: 1px solid var(--color-error);
  border-radius: var(--radius-md);
  background: var(--color-error-container);
  color: var(--color-on-error-container);
}

.character-list__error-copy {
  min-width: 0;
}

.character-list__error-title {
  margin: 0;
  font: 600 14px/20px var(--font-sans);
  color: var(--color-error);
}

.character-list__error-message {
  margin: 4px 0 0;
  font: 400 13px/20px var(--font-sans);
}

.character-list__loading {
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-md) 0;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-list__spinner {
  width: 16px;
  height: 16px;
  border: 2px solid color-mix(in srgb, var(--color-primary) 20%, transparent);
  border-top-color: var(--color-primary);
  border-radius: 999px;
  animation: character-list-spin 0.8s linear infinite;
}

.character-list__empty {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-sm);
  padding: var(--space-xl);
  border: 1px dashed var(--color-outline-variant);
  border-radius: var(--radius-lg);
  background:
    linear-gradient(
      180deg,
      color-mix(in srgb, var(--color-fiction-bg) 35%, var(--color-surface)),
      var(--color-surface)
    );
}

.character-list__empty-icon {
  width: 48px;
  height: 48px;
  display: grid;
  place-items: center;
  border-radius: 999px;
  border: 1px solid var(--color-fiction-line);
  background: var(--color-fiction-bg);
  color: var(--color-fiction);
}

.character-list__empty-icon-text {
  font: 500 22px/1 var(--font-heading);
}

.character-list__empty-title {
  margin: var(--space-xs) 0 0;
  font: 600 20px/28px var(--font-heading);
  color: var(--color-on-surface);
}

.character-list__empty-text {
  margin: 0;
  max-width: 56ch;
  font: 400 14px/22px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-list__items {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: var(--space-md);
}

.character-list__item {
  min-width: 0;
}

.character-list__button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 40px;
  padding: 9px 16px;
  border: 1px solid var(--color-outline-variant);
  border-radius: 999px;
  background: transparent;
  color: var(--color-on-surface);
  font: 500 14px/20px var(--font-sans);
  cursor: pointer;
  white-space: nowrap;
  transition:
    background-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    border-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    color var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.character-list__button:hover {
  background: color-mix(in srgb, var(--color-on-surface) 5%, transparent);
}

.character-list__button:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.character-list__button--primary {
  border-color: var(--color-primary);
  background: var(--color-primary);
  color: var(--color-on-primary);
}

.character-list__button--primary:hover {
  background: var(--color-primary-pressed);
  border-color: var(--color-primary-pressed);
}

.character-list__button--ghost {
  background: transparent;
}

@keyframes character-list-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 720px) {
  .character-list__header {
    flex-direction: column;
    align-items: stretch;
  }

  .character-list__header-actions {
    align-items: flex-start;
  }

  .character-list__empty {
    padding: var(--space-lg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .character-list__spinner {
    animation-duration: 1.6s;
  }
}
</style>
