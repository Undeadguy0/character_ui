<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import { storeToRefs } from 'pinia'

import { useCharactersStore } from '@/stores/characters'
import { useLoreSuggestionsStore } from '@/stores/loreSuggestions'
import type { LoreSuggestion, LoreSuggestionStatus } from '@/types/loreSuggestion'

const charactersStore = useCharactersStore()
const loreStore = useLoreSuggestionsStore()

const { selectedCharacterId, selectedCharacter } = storeToRefs(charactersStore)
const {
  suggestions,
  isLoading,
  isGenerating,
  isActing,
  actingSuggestionId,
  error,
  generationMessage,
} = storeToRefs(loreStore)

const FIELD_LABELS: Record<string, string> = {
  name: 'Имя',
  system_prompt: 'Системный промпт',
  backstory: 'Биография',
  lore: 'Лор',
  city: 'Город',
  country: 'Страна',
}

const STATUS_LABELS: Record<LoreSuggestionStatus, string> = {
  pending: 'Ожидает решения',
  accepted: 'Принято',
  rejected: 'Отклонено',
}

const dateTimeFormatter = new Intl.DateTimeFormat('ru-RU', {
  dateStyle: 'medium',
  timeStyle: 'short',
})

const hasCharacter = computed(() => selectedCharacterId.value !== null)
const hasSuggestions = computed(() => suggestions.value.length > 0)
const showEmptyState = computed(
  () =>
    hasCharacter.value &&
    !isLoading.value &&
    !hasSuggestions.value &&
    !error.value &&
    !generationMessage.value,
)

function fieldLabel(key: string): string {
  return FIELD_LABELS[key] ?? key
}

function formatDateTime(value: string | null): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return dateTimeFormatter.format(date)
}

function formatFieldValue(value: string | undefined): string {
  if (value === undefined || value === null) return '—'
  const trimmed = value.trim()
  return trimmed === '' ? '—' : value
}

function proposedEntries(suggestion: LoreSuggestion): Array<{
  key: string
  label: string
  currentValue: string
  proposedValue: string
}> {
  return Object.entries(suggestion.proposed_fields ?? {}).map(([key, proposedValue]) => ({
    key,
    label: fieldLabel(key),
    currentValue: formatFieldValue(suggestion.current_fields?.[key]),
    proposedValue: formatFieldValue(proposedValue),
  }))
}

function isPending(suggestion: LoreSuggestion): boolean {
  return suggestion.status === 'pending'
}

function isSuggestionActing(suggestionId: string): boolean {
  return actingSuggestionId.value === suggestionId
}

async function loadForSelectedCharacter(): Promise<void> {
  const characterId = selectedCharacterId.value
  if (!characterId) {
    loreStore.reset()
    return
  }
  loreStore.setCharacterScope(characterId)
  try {
    await loreStore.loadSuggestions(characterId)
  } catch {
    // Store exposes a user-safe error message.
  }
}

async function onGenerate(): Promise<void> {
  const characterId = selectedCharacterId.value
  if (!characterId || isGenerating.value) return
  await loreStore.generateSuggestion(characterId)
}

async function onAccept(suggestionId: string): Promise<void> {
  const characterId = selectedCharacterId.value
  if (!characterId || isActing.value) return
  try {
    await loreStore.acceptSuggestion(characterId, suggestionId)
  } catch {
    // Store exposes a user-safe error message.
  }
}

async function onReject(suggestionId: string): Promise<void> {
  const characterId = selectedCharacterId.value
  if (!characterId || isActing.value) return
  try {
    await loreStore.rejectSuggestion(characterId, suggestionId)
  } catch {
    // Store exposes a user-safe error message.
  }
}

async function onRefresh(): Promise<void> {
  await loadForSelectedCharacter()
}

watch(
  selectedCharacterId,
  () => {
    void loadForSelectedCharacter()
  },
  { immediate: false },
)

onMounted(() => {
  void loadForSelectedCharacter()
})
</script>

<template>
  <section class="lore-suggestions" aria-label="Предложения по лору">
    <header class="lore-suggestions__header">
      <div class="lore-suggestions__heading">
        <p class="lore-suggestions__eyebrow">Лор</p>
        <h2 class="lore-suggestions__title">Предложения по обновлению</h2>
        <p class="lore-suggestions__subtitle">
          <template v-if="selectedCharacter">
            Для персонажа «{{ selectedCharacter.name }}». Изменения применяются только после вашего
            подтверждения.
          </template>
          <template v-else>
            Выберите персонажа, чтобы запросить или проверить предложения по лору.
          </template>
        </p>
      </div>

      <div class="lore-suggestions__actions">
        <button
          type="button"
          class="lore-suggestions__btn lore-suggestions__btn--secondary"
          :disabled="!hasCharacter || isLoading || isGenerating"
          @click="onRefresh"
        >
          Обновить
        </button>
        <button
          type="button"
          class="lore-suggestions__btn lore-suggestions__btn--primary"
          :disabled="!hasCharacter || isGenerating || isLoading"
          @click="onGenerate"
        >
          <span
            v-if="isGenerating"
            class="lore-suggestions__spinner"
            aria-hidden="true"
          />
          {{ isGenerating ? 'Генерируем…' : 'Предложить правку' }}
        </button>
      </div>
    </header>

    <p v-if="!hasCharacter" class="lore-suggestions__state">
      Персонаж не выбран.
    </p>

    <p
      v-else-if="isLoading && !hasSuggestions"
      class="lore-suggestions__state"
      role="status"
      aria-live="polite"
    >
      Загружаем предложения…
    </p>

    <div
      v-if="generationMessage"
      class="lore-suggestions__notice"
      role="status"
      aria-live="polite"
    >
      <p class="lore-suggestions__notice-title">Результат проверки</p>
      <p class="lore-suggestions__notice-text">{{ generationMessage }}</p>
    </div>

    <div
      v-if="error && error !== generationMessage"
      class="lore-suggestions__error"
      role="alert"
    >
      <p class="lore-suggestions__error-title">Не удалось выполнить действие</p>
      <p class="lore-suggestions__error-text">{{ error }}</p>
    </div>

    <p v-if="showEmptyState" class="lore-suggestions__state lore-suggestions__state--empty">
      Предложений пока нет. Нажмите «Предложить правку», чтобы проверить, есть ли осмысленные
      обновления для лора.
    </p>

    <ul v-if="hasSuggestions" class="lore-suggestions__list">
      <li
        v-for="suggestion in suggestions"
        :key="suggestion.id"
        class="lore-suggestions__card"
      >
        <div class="lore-suggestions__card-head">
          <div class="lore-suggestions__card-meta">
            <span
              class="lore-suggestions__status"
              :class="`lore-suggestions__status--${suggestion.status}`"
            >
              {{ STATUS_LABELS[suggestion.status] }}
            </span>
            <span class="lore-suggestions__date">
              Создано: {{ formatDateTime(suggestion.created_at) }}
            </span>
            <span v-if="suggestion.decided_at" class="lore-suggestions__date">
              Решение: {{ formatDateTime(suggestion.decided_at) }}
            </span>
          </div>

          <div v-if="isPending(suggestion)" class="lore-suggestions__card-actions">
            <button
              type="button"
              class="lore-suggestions__btn lore-suggestions__btn--accept"
              :disabled="isActing || isGenerating"
              @click="onAccept(suggestion.id)"
            >
              {{ isSuggestionActing(suggestion.id) ? 'Сохраняем…' : 'Принять' }}
            </button>
            <button
              type="button"
              class="lore-suggestions__btn lore-suggestions__btn--reject"
              :disabled="isActing || isGenerating"
              @click="onReject(suggestion.id)"
            >
              {{ isSuggestionActing(suggestion.id) ? 'Сохраняем…' : 'Отклонить' }}
            </button>
          </div>
        </div>

        <div v-if="suggestion.reason" class="lore-suggestions__reason">
          <p class="lore-suggestions__label">Причина</p>
          <p class="lore-suggestions__reason-text">{{ suggestion.reason }}</p>
        </div>

        <div class="lore-suggestions__changes">
          <p class="lore-suggestions__label">Предлагаемые изменения</p>
          <ul v-if="proposedEntries(suggestion).length > 0" class="lore-suggestions__change-list">
            <li
              v-for="entry in proposedEntries(suggestion)"
              :key="entry.key"
              class="lore-suggestions__change"
            >
              <p class="lore-suggestions__change-field">{{ entry.label }}</p>
              <div class="lore-suggestions__diff">
                <div class="lore-suggestions__diff-block">
                  <span class="lore-suggestions__diff-label">Сейчас</span>
                  <p class="lore-suggestions__diff-value">{{ entry.currentValue }}</p>
                </div>
                <div class="lore-suggestions__diff-arrow" aria-hidden="true">→</div>
                <div class="lore-suggestions__diff-block lore-suggestions__diff-block--proposed">
                  <span class="lore-suggestions__diff-label">Предлагается</span>
                  <p class="lore-suggestions__diff-value">{{ entry.proposedValue }}</p>
                </div>
              </div>
            </li>
          </ul>
          <p v-else class="lore-suggestions__empty-changes">
            Поля для изменения не указаны.
          </p>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.lore-suggestions {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  padding: var(--space-panel-padding, 20px);
  background: var(--color-surface);
  color: var(--color-on-surface);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-lg);
  min-width: 0;
}

.lore-suggestions__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  flex-wrap: wrap;
}

.lore-suggestions__heading {
  min-width: 0;
  flex: 1;
}

.lore-suggestions__eyebrow {
  margin: 0 0 var(--space-xxs);
  color: var(--color-on-surface-variant);
  font: 600 11px/16px var(--font-sans);
  letter-spacing: 0.4px;
  text-transform: uppercase;
}

.lore-suggestions__title {
  margin: 0;
  font: 600 20px/28px var(--font-sans);
  color: var(--color-on-surface);
}

.lore-suggestions__subtitle {
  margin: var(--space-xs) 0 0;
  color: var(--color-on-surface-variant);
  font: 400 13px/20px var(--font-sans);
  max-width: 720px;
}

.lore-suggestions__actions {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  flex-wrap: wrap;
}

.lore-suggestions__btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-xs);
  min-height: 36px;
  padding: 7px 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-outline);
  font: 600 13px/18px var(--font-sans);
  cursor: pointer;
  white-space: nowrap;
  background: var(--color-surface);
  color: var(--color-on-surface);
}

.lore-suggestions__btn:hover:not(:disabled) {
  background: var(--color-surface2);
}

.lore-suggestions__btn:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.lore-suggestions__btn:disabled {
  opacity: 0.6;
  cursor: default;
}

.lore-suggestions__btn--primary {
  background: var(--color-primary);
  color: var(--color-on-primary, #fff);
  border-color: var(--color-primary);
}

.lore-suggestions__btn--primary:hover:not(:disabled) {
  filter: brightness(0.96);
  background: var(--color-primary);
}

.lore-suggestions__btn--secondary {
  color: var(--color-primary);
}

.lore-suggestions__btn--accept {
  min-height: 32px;
  padding: 5px 12px;
  font-size: 12px;
  color: var(--color-success, #2e7d5b);
  border-color: color-mix(in srgb, var(--color-success, #2e7d5b) 40%, var(--color-outline));
  background: color-mix(in srgb, var(--color-success, #2e7d5b) 8%, var(--color-surface));
}

.lore-suggestions__btn--reject {
  min-height: 32px;
  padding: 5px 12px;
  font-size: 12px;
  color: var(--color-error);
  border-color: color-mix(in srgb, var(--color-error) 35%, var(--color-outline));
  background: color-mix(in srgb, var(--color-error) 6%, var(--color-surface));
}

.lore-suggestions__spinner {
  width: 14px;
  height: 14px;
  border: 2px solid currentColor;
  border-right-color: transparent;
  border-radius: 50%;
  animation: lore-suggestions-spin 0.8s linear infinite;
}

@keyframes lore-suggestions-spin {
  to {
    transform: rotate(360deg);
  }
}

.lore-suggestions__state {
  margin: 0;
  padding: var(--space-md);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
  color: var(--color-on-surface-variant);
  font: 400 13px/20px var(--font-sans);
}

.lore-suggestions__state--empty {
  border: 1px dashed var(--color-outline-variant);
}

.lore-suggestions__notice {
  padding: var(--space-md);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-info);
  background: var(--color-info-container);
  color: var(--color-on-surface);
}

.lore-suggestions__notice-title {
  margin: 0;
  font: 600 13px/18px var(--font-sans);
  color: var(--color-info);
}

.lore-suggestions__notice-text {
  margin: var(--space-xxs) 0 0;
  font: 400 13px/20px var(--font-sans);
}

.lore-suggestions__error {
  padding: var(--space-md);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-error);
  background: var(--color-error-container);
  color: var(--color-on-error-container);
}

.lore-suggestions__error-title {
  margin: 0;
  font: 600 13px/18px var(--font-sans);
  color: var(--color-error);
}

.lore-suggestions__error-text {
  margin: var(--space-xxs) 0 0;
  font: 400 13px/20px var(--font-sans);
}

.lore-suggestions__list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.lore-suggestions__card {
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.lore-suggestions__card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  flex-wrap: wrap;
}

.lore-suggestions__card-meta {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  flex-wrap: wrap;
  min-width: 0;
}

.lore-suggestions__status {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  padding: 2px 10px;
  border-radius: 999px;
  font: 600 11px/16px var(--font-sans);
  letter-spacing: 0.2px;
  border: 1px solid transparent;
}

.lore-suggestions__status--pending {
  color: #8a5a00;
  background: #fff6df;
  border-color: #f0d79a;
}

.lore-suggestions__status--accepted {
  color: var(--color-success, #2e7d5b);
  background: color-mix(in srgb, var(--color-success, #2e7d5b) 10%, var(--color-surface));
  border-color: color-mix(in srgb, var(--color-success, #2e7d5b) 30%, transparent);
}

.lore-suggestions__status--rejected {
  color: var(--color-on-surface-variant);
  background: var(--color-surface);
  border-color: var(--color-outline-variant);
}

.lore-suggestions__date {
  color: var(--color-on-surface-variant);
  font: 400 12px/16px var(--font-sans);
}

.lore-suggestions__card-actions {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  flex-wrap: wrap;
}

.lore-suggestions__label {
  margin: 0 0 var(--space-xs);
  color: var(--color-on-surface-variant);
  font: 600 11px/16px var(--font-sans);
  letter-spacing: 0.3px;
  text-transform: uppercase;
}

.lore-suggestions__reason-text {
  margin: 0;
  font: 400 14px/22px var(--font-sans);
  color: var(--color-on-surface);
  white-space: pre-wrap;
}

.lore-suggestions__change-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.lore-suggestions__change {
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  border: 1px solid var(--color-outline-variant);
}

.lore-suggestions__change-field {
  margin: 0 0 var(--space-xs);
  font: 600 13px/18px var(--font-sans);
  color: var(--color-on-surface);
}

.lore-suggestions__diff {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  gap: var(--space-sm);
  align-items: start;
}

.lore-suggestions__diff-block {
  min-width: 0;
  padding: var(--space-sm);
  border-radius: var(--radius-sm);
  background: var(--color-surface2);
}

.lore-suggestions__diff-block--proposed {
  background: color-mix(in srgb, var(--color-primary) 6%, var(--color-surface2));
}

.lore-suggestions__diff-label {
  display: block;
  margin-bottom: 4px;
  color: var(--color-on-surface-variant);
  font: 600 11px/14px var(--font-sans);
  text-transform: uppercase;
  letter-spacing: 0.2px;
}

.lore-suggestions__diff-value {
  margin: 0;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface);
  white-space: pre-wrap;
  word-break: break-word;
}

.lore-suggestions__diff-arrow {
  align-self: center;
  color: var(--color-on-surface-variant);
  font: 600 16px/1 var(--font-sans);
  padding-top: 18px;
}

.lore-suggestions__empty-changes {
  margin: 0;
  color: var(--color-on-surface-variant);
  font: 400 13px/20px var(--font-sans);
}

@media (max-width: 720px) {
  .lore-suggestions__diff {
    grid-template-columns: minmax(0, 1fr);
  }

  .lore-suggestions__diff-arrow {
    padding-top: 0;
    justify-self: center;
    transform: rotate(90deg);
  }
}
</style>
