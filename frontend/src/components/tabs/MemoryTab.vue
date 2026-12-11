<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import ErrorBanner from '@/components/common/ErrorBanner.vue'
import { useCharactersStore } from '@/stores/characters'
import { useMemoryStore } from '@/stores/memory'
import type { MemoryFact, MemorySubjectType } from '@/types/memory'

const charactersStore = useCharactersStore()
const memoryStore = useMemoryStore()

const deletingIds = ref<Set<string>>(new Set())
const hasLoadedOnce = ref(false)

const SUBJECT_LABELS: Record<MemorySubjectType, string> = {
  user: 'О вас',
  character: 'О персонаже',
  friend: 'О друге персонажа',
}

const dateFormatter = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

const selectedCharacterId = computed(() => charactersStore.selectedCharacterId)
const hasSelectedCharacter = computed(() => !!selectedCharacterId.value)
const selectedCharacterName = computed(() => charactersStore.selectedCharacter?.name?.trim() || '')

const facts = computed(() => memoryStore.facts)
const isLoading = computed(() => memoryStore.isLoading)
const errorMessage = computed(() => memoryStore.error)
const showEmptyState = computed(
  () =>
    hasSelectedCharacter.value &&
    hasLoadedOnce.value &&
    !isLoading.value &&
    !errorMessage.value &&
    facts.value.length === 0,
)

function formatDate(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return dateFormatter.format(date)
}

function formatImportance(value: number): string {
  const normalized = Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0
  return `${Math.round(normalized * 100)} %`
}

function subjectLabel(fact: MemoryFact): string {
  return SUBJECT_LABELS[fact.subject_type] ?? 'Факт'
}

function subjectName(fact: MemoryFact): string {
  const name = fact.subject_name?.trim()
  return name || 'Без имени'
}

function isDeleting(factId: string): boolean {
  return deletingIds.value.has(factId)
}

function markDeleting(factId: string, deleting: boolean): void {
  const next = new Set(deletingIds.value)
  if (deleting) {
    next.add(factId)
  } else {
    next.delete(factId)
  }
  deletingIds.value = next
}

async function loadFacts(): Promise<void> {
  if (!selectedCharacterId.value) return
  memoryStore.clearError()
  try {
    await memoryStore.loadFacts()
  } catch {
    // Store exposes a user-safe error message.
  } finally {
    hasLoadedOnce.value = true
  }
}

async function onDeleteFact(fact: MemoryFact): Promise<void> {
  if (!selectedCharacterId.value || isDeleting(fact.id)) return

  markDeleting(fact.id, true)
  try {
    await memoryStore.deleteFact(fact.id)
  } catch {
    // Store restores the fact and exposes a user-safe error message.
  } finally {
    markDeleting(fact.id, false)
  }
}

function onRetry(): void {
  void loadFacts()
}

function syncCharacterContext(characterId: string | null): void {
  deletingIds.value = new Set()
  hasLoadedOnce.value = false
  memoryStore.setCharacterId(characterId)
  if (characterId) {
    void loadFacts()
  }
}

watch(
  selectedCharacterId,
  (characterId) => {
    syncCharacterContext(characterId)
  },
  { immediate: false },
)

onMounted(() => {
  syncCharacterContext(selectedCharacterId.value)
})
</script>

<template>
  <section class="memory-tab" aria-labelledby="memory-tab-title">
    <header class="memory-tab__header">
      <div class="memory-tab__heading">
        <p class="memory-tab__eyebrow">Память</p>
        <h2 id="memory-tab-title" class="memory-tab__title">Факты о вас</h2>
        <p class="memory-tab__subtitle">
          <template v-if="selectedCharacterName">
            Здесь собраны факты, которые персонаж «{{ selectedCharacterName }}» запомнил из разговоров.
          </template>
          <template v-else>
            Здесь собраны факты, которые выбранный персонаж запомнил из разговоров.
          </template>
        </p>
      </div>

      <button
        type="button"
        class="memory-tab__refresh"
        :disabled="isLoading || !hasSelectedCharacter"
        @click="onRetry"
      >
        {{ isLoading ? 'Обновляю…' : 'Обновить' }}
      </button>
    </header>

    <div
      v-if="!hasSelectedCharacter"
      class="memory-tab__empty"
      role="status"
      aria-live="polite"
    >
      <p class="memory-tab__empty-title">Персонаж не выбран</p>
      <p class="memory-tab__empty-text">
        Выберите персонажа, чтобы посмотреть и изменить его память.
      </p>
    </div>

    <template v-else>
      <div v-if="errorMessage" class="memory-tab__error">
        <ErrorBanner
          title="Не удалось обновить память"
          :message="errorMessage"
          @retry="onRetry"
        />
      </div>

      <p
        v-if="isLoading && facts.length === 0"
        class="memory-tab__status"
        role="status"
        aria-live="polite"
      >
        Загружаю сохранённые факты…
      </p>

      <div
        v-else-if="showEmptyState"
        class="memory-tab__empty"
        role="status"
        aria-live="polite"
      >
        <p class="memory-tab__empty-title">пока нет фактов</p>
        <p class="memory-tab__empty-text">
          Когда в разговоре появится что-то важное, это сохранится здесь.
        </p>
      </div>

      <ul v-else-if="facts.length > 0" class="memory-tab__list" aria-label="Список сохранённых фактов">
        <li v-for="fact in facts" :key="fact.id" class="memory-tab__item">
          <article class="memory-fact">
            <div class="memory-fact__top">
              <div class="memory-fact__subject">
                <span class="memory-fact__subject-type">{{ subjectLabel(fact) }}</span>
                <span class="memory-fact__subject-name">{{ subjectName(fact) }}</span>
              </div>

              <button
                type="button"
                class="memory-fact__delete"
                :disabled="isDeleting(fact.id)"
                :aria-label="`Удалить факт: ${fact.content}`"
                @click="onDeleteFact(fact)"
              >
                {{ isDeleting(fact.id) ? 'Удаляю…' : 'Удалить' }}
              </button>
            </div>

            <p class="memory-fact__content">{{ fact.content }}</p>

            <dl class="memory-fact__meta" aria-label="Метаданные факта">
              <div class="memory-fact__meta-item">
                <dt class="memory-fact__meta-term">Важность</dt>
                <dd class="memory-fact__meta-value">{{ formatImportance(fact.importance) }}</dd>
              </div>
              <div class="memory-fact__meta-item">
                <dt class="memory-fact__meta-term">Последний раз</dt>
                <dd class="memory-fact__meta-value">
                  <time :datetime="fact.last_seen_at">{{ formatDate(fact.last_seen_at) }}</time>
                </dd>
              </div>
              <div class="memory-fact__meta-item">
                <dt class="memory-fact__meta-term">Запомнено</dt>
                <dd class="memory-fact__meta-value">
                  <time :datetime="fact.created_at">{{ formatDate(fact.created_at) }}</time>
                </dd>
              </div>
            </dl>
          </article>
        </li>
      </ul>

      <p
        v-if="isLoading && facts.length > 0"
        class="memory-tab__status memory-tab__status--inline"
        role="status"
        aria-live="polite"
      >
        Обновляю список…
      </p>
    </template>
  </section>
</template>

<style scoped>
.memory-tab {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  padding: var(--space-xl) var(--space-lg);
  min-width: 0;
  color: var(--color-on-surface);
}

.memory-tab__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.memory-tab__heading {
  min-width: 0;
}

.memory-tab__eyebrow {
  margin: 0 0 var(--space-xs);
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.memory-tab__title {
  margin: 0;
  font: 600 22px/28px var(--font-heading);
  color: var(--color-on-surface);
  letter-spacing: -0.2px;
}

.memory-tab__subtitle {
  margin: var(--space-xs) 0 0;
  max-width: 56ch;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.memory-tab__refresh {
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

.memory-tab__refresh:hover:enabled {
  background: var(--color-surface2);
}

.memory-tab__refresh:focus-visible,
.memory-fact__delete:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.memory-tab__refresh:disabled,
.memory-fact__delete:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.memory-tab__error {
  min-width: 0;
}

.memory-tab__status {
  margin: 0;
  padding: var(--space-lg);
  border: 1px dashed var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.memory-tab__status--inline {
  padding: var(--space-sm) 0 0;
  border: 0;
  background: transparent;
}

.memory-tab__empty {
  padding: var(--space-xl) var(--space-lg);
  border: 1px dashed var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
}

.memory-tab__empty-title {
  margin: 0;
  font: 500 16px/24px var(--font-heading);
  color: var(--color-on-surface);
}

.memory-tab__empty-text {
  margin: var(--space-xs) 0 0;
  max-width: 48ch;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.memory-tab__list {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  margin: 0;
  padding: 0;
  list-style: none;
}

.memory-tab__item {
  min-width: 0;
}

.memory-fact {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  padding: var(--space-lg);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface);
}

.memory-fact__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.memory-fact__subject {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 6px 10px;
  min-width: 0;
}

.memory-fact__subject-type {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  background: var(--color-surface2);
  border: 1px solid var(--color-outline-variant);
  font: 600 11px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.memory-fact__subject-name {
  font: 500 13px/18px var(--font-sans);
  color: var(--color-on-surface);
  word-break: break-word;
}

.memory-fact__delete {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 32px;
  padding: 5px 10px;
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-error, #a03a2f);
  font: 600 12px/16px var(--font-sans);
  cursor: pointer;
  white-space: nowrap;
}

.memory-fact__delete:hover:enabled {
  background: var(--color-error-container, #f8ecea);
  border-color: var(--color-error, #a03a2f);
}

.memory-fact__content {
  margin: 0;
  font: 400 15px/24px var(--font-sans);
  color: var(--color-on-surface);
  white-space: pre-wrap;
  word-break: break-word;
}

.memory-fact__meta {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-sm) var(--space-md);
  margin: 0;
  padding-top: var(--space-sm);
  border-top: 1px solid var(--color-divider);
}

.memory-fact__meta-item {
  min-width: 0;
}

.memory-fact__meta-term {
  margin: 0;
  font: 500 10px/14px var(--font-sans);
  letter-spacing: 0.4px;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.memory-fact__meta-value {
  margin: 4px 0 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface);
}

@media (max-width: 720px) {
  .memory-tab {
    padding: var(--space-lg) var(--space-md);
  }

  .memory-tab__header {
    flex-direction: column;
    align-items: stretch;
  }

  .memory-tab__refresh {
    align-self: flex-start;
  }

  .memory-fact__top {
    flex-direction: column;
    align-items: stretch;
  }

  .memory-fact__delete {
    align-self: flex-start;
  }

  .memory-fact__meta {
    grid-template-columns: 1fr;
  }
}
</style>
