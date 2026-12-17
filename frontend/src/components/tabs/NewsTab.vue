<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import { useCharactersStore } from '@/stores/characters'
import { useNewsStore } from '@/stores/news'
import type { NewsItem, NewsScope, NewsSource, NewsSourceCreateRequest } from '@/types/news'

const charactersStore = useCharactersStore()
const newsStore = useNewsStore()

const selectedCharacterId = computed(() => charactersStore.selectedCharacterId)
const hasSelectedCharacter = computed(() => !!selectedCharacterId.value)
const selectedCharacterName = computed(() => charactersStore.selectedCharacter?.name?.trim() || '')

const hasItems = computed(() => newsStore.items.length > 0)
const showEmpty = computed(
  () => hasSelectedCharacter.value && !newsStore.isLoading && !newsStore.error && !hasItems.value,
)
const showError = computed(
  () => hasSelectedCharacter.value && !newsStore.isLoading && !!newsStore.error && !hasItems.value,
)
const showList = computed(() => hasSelectedCharacter.value && hasItems.value)

const refreshLabel = computed(() => (newsStore.isRefreshing ? 'Обновляем…' : 'Обновить'))

const itemCountLabel = computed(() => {
  const count = newsStore.items.length
  if (count === 0) return ''
  return String(count)
})

type SourceFormMode = 'create' | 'edit'

const isSourceFormOpen = ref(false)
const sourceFormMode = ref<SourceFormMode>('create')
const editingSourceId = ref<string | null>(null)
const sourceName = ref('')
const sourceFeedUrl = ref('')
const sourceScope = ref<NewsScope>('city')
const sourceEnabled = ref(true)
const sourceFormError = ref<string | null>(null)
const sourceSubmitting = ref(false)
const deletingSourceIds = ref<Set<string>>(new Set())
const refreshingSourceIds = ref<Set<string>>(new Set())

function scopeLabel(scope: NewsScope): string {
  return scope === 'city' ? 'Город' : 'Страна'
}

function sourceStatusLabel(source: NewsSource): string {
  if (source.last_error) return 'Ошибка'
  if (source.last_success_at) return 'Ок'
  return 'Ещё не обновлялся'
}

function sourceStatusClass(source: NewsSource): string {
  if (source.last_error) return 'news-tab__source-status--error'
  if (source.last_success_at) return 'news-tab__source-status--ok'
  return 'news-tab__source-status--idle'
}

function formatDate(iso: string | null | undefined): string {
  if (!iso) return 'Дата не указана'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return 'Дата не указана'
  return date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: 'long',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}

function isoTitle(iso: string | null | undefined): string | undefined {
  if (!iso) return undefined
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return undefined
  return date.toISOString()
}

function displayDate(item: NewsItem): string {
  return formatDate(item.published_at ?? item.fetched_at)
}

function displayDateIso(item: NewsItem): string | undefined {
  return isoTitle(item.published_at ?? item.fetched_at)
}

function datePrefix(item: NewsItem): string {
  return item.published_at ? 'Опубликовано' : 'Загружено'
}

function sourceInitial(name: string): string {
  const trimmed = name.trim()
  if (!trimmed) return 'Н'
  return trimmed.charAt(0).toUpperCase()
}

function itemAriaLabel(item: NewsItem): string {
  const date = displayDate(item)
  return `Новость: ${item.title}. Источник: ${item.source_name}. ${datePrefix(item)}: ${date}`
}

function isDeletingSource(sourceId: string): boolean {
  return deletingSourceIds.value.has(sourceId)
}

function isRefreshingSource(sourceId: string): boolean {
  return refreshingSourceIds.value.has(sourceId)
}

function markSet(setRef: { value: Set<string> }, id: string, on: boolean): void {
  const next = new Set(setRef.value)
  if (on) next.add(id)
  else next.delete(id)
  setRef.value = next
}

function resetSourceForm(): void {
  isSourceFormOpen.value = false
  sourceFormMode.value = 'create'
  editingSourceId.value = null
  sourceName.value = ''
  sourceFeedUrl.value = ''
  sourceScope.value = 'city'
  sourceEnabled.value = true
  sourceFormError.value = null
  sourceSubmitting.value = false
}

function openCreateSourceForm(): void {
  resetSourceForm()
  isSourceFormOpen.value = true
  sourceFormMode.value = 'create'
}

function openEditSourceForm(source: NewsSource): void {
  isSourceFormOpen.value = true
  sourceFormMode.value = 'edit'
  editingSourceId.value = source.id
  sourceName.value = source.name
  sourceFeedUrl.value = source.feed_url
  sourceScope.value = source.scope
  sourceEnabled.value = source.enabled
  sourceFormError.value = null
}

function validateSourceForm(): string | null {
  if (!sourceName.value.trim()) return 'Укажите название источника.'
  if (!sourceFeedUrl.value.trim()) return 'Укажите URL RSS/Atom-ленты.'
  try {
    const url = new URL(sourceFeedUrl.value.trim())
    if (url.protocol !== 'http:' && url.protocol !== 'https:') {
      return 'URL должен начинаться с http:// или https://.'
    }
  } catch {
    return 'Укажите корректный URL источника.'
  }
  return null
}

async function submitSourceForm(): Promise<void> {
  if (!selectedCharacterId.value || sourceSubmitting.value) return
  const validationError = validateSourceForm()
  if (validationError) {
    sourceFormError.value = validationError
    return
  }

  sourceSubmitting.value = true
  sourceFormError.value = null
  try {
    if (sourceFormMode.value === 'create') {
      const request: NewsSourceCreateRequest = {
        name: sourceName.value.trim(),
        feed_url: sourceFeedUrl.value.trim(),
        scope: sourceScope.value,
        enabled: sourceEnabled.value,
      }
      await newsStore.createSource(request)
    } else if (editingSourceId.value) {
      await newsStore.updateSource(editingSourceId.value, {
        name: sourceName.value.trim(),
        feed_url: sourceFeedUrl.value.trim(),
        scope: sourceScope.value,
        enabled: sourceEnabled.value,
      })
    }
    resetSourceForm()
  } catch {
    sourceFormError.value = newsStore.error ?? 'Не удалось сохранить источник.'
  } finally {
    sourceSubmitting.value = false
  }
}

async function handleDeleteSource(source: NewsSource): Promise<void> {
  if (!selectedCharacterId.value || isDeletingSource(source.id)) return
  const confirmed = window.confirm(`Удалить источник «${source.name}»? Его новости тоже будут удалены.`)
  if (!confirmed) return

  markSet(deletingSourceIds, source.id, true)
  try {
    await newsStore.removeSource(source.id)
    if (editingSourceId.value === source.id) {
      resetSourceForm()
    }
  } catch {
    // Store exposes a user-safe error message.
  } finally {
    markSet(deletingSourceIds, source.id, false)
  }
}

async function handleRefresh(): Promise<void> {
  if (!selectedCharacterId.value) return
  try {
    await newsStore.refresh()
  } catch {
    // Store exposes a user-safe error message; keep the current list visible.
  }
}

async function handleRefreshSource(source: NewsSource): Promise<void> {
  if (!selectedCharacterId.value || isRefreshingSource(source.id)) return
  markSet(refreshingSourceIds, source.id, true)
  try {
    await newsStore.refresh(source.id)
  } catch {
    // Store exposes a user-safe error message.
  } finally {
    markSet(refreshingSourceIds, source.id, false)
  }
}

async function loadInitial(): Promise<void> {
  if (!selectedCharacterId.value) return
  try {
    await newsStore.loadAll()
  } catch {
    // Store exposes a user-safe error message.
  }
}

function syncCharacterContext(characterId: string | null): void {
  resetSourceForm()
  deletingSourceIds.value = new Set()
  refreshingSourceIds.value = new Set()
  newsStore.setCharacterId(characterId)
  if (characterId) {
    void loadInitial()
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
  <section class="news-tab" aria-label="Новости">
    <header class="news-tab__header">
      <div class="news-tab__title-wrap">
        <p class="news-tab__eyebrow">Реальные новости</p>
        <div class="news-tab__title-row">
          <h2 class="news-tab__title">Лента персонажа</h2>
          <span v-if="itemCountLabel" class="news-tab__count" aria-label="Количество новостей">
            {{ itemCountLabel }}
          </span>
        </div>
        <p class="news-tab__subtitle">
          <template v-if="selectedCharacterName">
            Новости из RSS-источников персонажа «{{ selectedCharacterName }}». Это не вымышленные истории.
          </template>
          <template v-else>
            Новости из реальных RSS-источников выбранного персонажа. Это не вымышленные истории.
          </template>
        </p>
      </div>

      <div class="news-tab__actions">
        <button
          type="button"
          class="news-tab__refresh-btn"
          :disabled="!hasSelectedCharacter || newsStore.isLoading || newsStore.isRefreshing"
          :aria-busy="newsStore.isRefreshing"
          aria-label="Обновить список новостей"
          @click="handleRefresh"
        >
          <svg
            class="news-tab__refresh-icon"
            :class="{ 'news-tab__refresh-icon--spinning': newsStore.isRefreshing }"
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M21 12a9 9 0 1 1-2.64-6.36" />
            <path d="M21 3v6h-6" />
          </svg>
          <span>{{ refreshLabel }}</span>
        </button>
      </div>
    </header>

    <div class="news-tab__notice" role="note" aria-label="Примечание о достоверности">
      <span class="news-tab__notice-icon" aria-hidden="true">
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" />
        </svg>
      </span>
      <p class="news-tab__notice-text">
        <span class="news-tab__notice-strong">Только реальные новости.</span>
        Вымышленные истории из жизни персонажа здесь не публикуются — в чате они отмечены
        отдельно как вымысел.
      </p>
    </div>

    <div
      v-if="!hasSelectedCharacter"
      class="news-tab__state news-tab__state--empty"
      role="status"
      aria-live="polite"
    >
      <p class="news-tab__state-title">Персонаж не выбран</p>
      <p class="news-tab__state-body">
        Выберите персонажа, чтобы посмотреть его новости и настроить RSS-источники.
      </p>
    </div>

    <template v-else>
      <section class="news-tab__sources" aria-label="Источники новостей персонажа">
        <div class="news-tab__sources-header">
          <div>
            <h3 class="news-tab__sources-title">Источники RSS</h3>
            <p class="news-tab__sources-subtitle">
              Источники привязаны к выбранному персонажу и не смешиваются с другими персонажами.
            </p>
          </div>
          <button
            type="button"
            class="news-tab__secondary-btn"
            :disabled="newsStore.isLoading || newsStore.isRefreshing"
            @click="openCreateSourceForm"
          >
            Добавить источник
          </button>
        </div>

        <form
          v-if="isSourceFormOpen"
          class="news-tab__source-form"
          aria-label="Форма источника новостей"
          @submit.prevent="submitSourceForm"
        >
          <div class="news-tab__form-grid">
            <label class="news-tab__field">
              <span class="news-tab__field-label">Название</span>
              <input
                v-model="sourceName"
                class="news-tab__input"
                type="text"
                name="source-name"
                autocomplete="off"
                placeholder="Например: Новости Калининграда"
                :disabled="sourceSubmitting"
              />
            </label>

            <label class="news-tab__field">
              <span class="news-tab__field-label">Область</span>
              <select
                v-model="sourceScope"
                class="news-tab__input"
                name="source-scope"
                :disabled="sourceSubmitting"
              >
                <option value="city">Город</option>
                <option value="country">Страна</option>
              </select>
            </label>

            <label class="news-tab__field news-tab__field--wide">
              <span class="news-tab__field-label">URL RSS/Atom</span>
              <input
                v-model="sourceFeedUrl"
                class="news-tab__input"
                type="url"
                name="source-feed-url"
                autocomplete="off"
                placeholder="https://example.com/rss.xml"
                :disabled="sourceSubmitting"
              />
            </label>

            <label class="news-tab__checkbox-field">
              <input
                v-model="sourceEnabled"
                type="checkbox"
                name="source-enabled"
                :disabled="sourceSubmitting"
              />
              <span>Источник включён</span>
            </label>
          </div>

          <p v-if="sourceFormError" class="news-tab__form-error" role="alert">
            {{ sourceFormError }}
          </p>

          <div class="news-tab__form-actions">
            <button
              type="submit"
              class="news-tab__retry-btn"
              :disabled="sourceSubmitting"
            >
              {{ sourceSubmitting ? 'Сохраняю…' : (sourceFormMode === 'create' ? 'Сохранить источник' : 'Сохранить изменения') }}
            </button>
            <button
              type="button"
              class="news-tab__secondary-btn"
              :disabled="sourceSubmitting"
              @click="resetSourceForm"
            >
              Отмена
            </button>
          </div>
        </form>

        <p v-if="newsStore.sources.length === 0 && !newsStore.isLoading" class="news-tab__sources-empty">
          У этого персонажа пока нет источников. Добавьте RSS/Atom-ленту, чтобы показывать реальные новости.
        </p>

        <ul v-else class="news-tab__sources-list" aria-label="Список источников новостей">
          <li v-for="source in newsStore.sources" :key="source.id" class="news-tab__source-item">
            <div class="news-tab__source-main">
              <div class="news-tab__source-title-row">
                <p class="news-tab__source-name">{{ source.name }}</p>
                <span class="news-tab__source-badge">{{ scopeLabel(source.scope) }}</span>
                <span
                  class="news-tab__source-badge"
                  :class="source.enabled ? 'news-tab__source-badge--enabled' : 'news-tab__source-badge--disabled'"
                >
                  {{ source.enabled ? 'Включён' : 'Выключен' }}
                </span>
                <span class="news-tab__source-status" :class="sourceStatusClass(source)">
                  {{ sourceStatusLabel(source) }}
                </span>
              </div>
              <p class="news-tab__source-url" :title="source.feed_url">{{ source.feed_url }}</p>
              <p class="news-tab__source-meta">
                <span>Последняя попытка: {{ formatDate(source.last_fetched_at) }}</span>
                <span v-if="source.last_error" class="news-tab__source-error-text"> · {{ source.last_error }}</span>
              </p>
            </div>
            <div class="news-tab__source-actions">
              <button
                type="button"
                class="news-tab__small-btn"
                :disabled="isRefreshingSource(source.id) || newsStore.isRefreshing"
                @click="handleRefreshSource(source)"
              >
                {{ isRefreshingSource(source.id) ? 'Обновляем…' : 'Обновить' }}
              </button>
              <button
                type="button"
                class="news-tab__small-btn"
                :disabled="isDeletingSource(source.id)"
                @click="openEditSourceForm(source)"
              >
                Изменить
              </button>
              <button
                type="button"
                class="news-tab__small-btn news-tab__small-btn--danger"
                :disabled="isDeletingSource(source.id)"
                @click="handleDeleteSource(source)"
              >
                {{ isDeletingSource(source.id) ? 'Удаляю…' : 'Удалить' }}
              </button>
            </div>
          </li>
        </ul>
      </section>

      <div
        v-if="newsStore.isLoading && !hasItems"
        class="news-tab__loading"
        role="status"
        aria-live="polite"
        aria-label="Загрузка новостей"
      >
        <ul class="news-tab__skeleton-list" aria-hidden="true">
          <li v-for="n in 3" :key="n" class="news-tab__skeleton-item">
            <span class="news-tab__skeleton-line news-tab__skeleton-line--meta" />
            <span class="news-tab__skeleton-line news-tab__skeleton-line--title" />
            <span class="news-tab__skeleton-line news-tab__skeleton-line--body" />
            <span class="news-tab__skeleton-line news-tab__skeleton-line--link" />
          </li>
        </ul>
        <span class="sr-only">Загружаю новости…</span>
      </div>

      <div
        v-else-if="showError"
        class="news-tab__state news-tab__state--error"
        role="alert"
        aria-live="polite"
      >
        <p class="news-tab__state-title">Не удалось загрузить новости</p>
        <p class="news-tab__state-body">{{ newsStore.error }}</p>
        <button
          type="button"
          class="news-tab__retry-btn"
          :disabled="newsStore.isLoading || newsStore.isRefreshing"
          @click="loadInitial"
        >
          Попробовать ещё раз
        </button>
      </div>

      <div
        v-else-if="showEmpty"
        class="news-tab__state news-tab__state--empty"
        role="status"
        aria-live="polite"
      >
        <span class="news-tab__state-icon" aria-hidden="true">
          <svg
            width="28"
            height="28"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M4 5h12a2 2 0 0 1 2 2v11a1 1 0 0 1-1 1H5a2 2 0 0 1-2-2V6a1 1 0 0 1 1-1Z" />
            <path d="M18 8h2a1 1 0 0 1 1 1v8a2 2 0 0 1-2 2H6" />
            <path d="M7 9h7" />
            <path d="M7 13h7" />
            <path d="M7 16h4" />
          </svg>
        </span>
        <p class="news-tab__state-title">Пока нет новостей</p>
        <p class="news-tab__state-body">
          Когда появятся свежие новости из настроенных источников, они отобразятся здесь. Можно
          нажать «Обновить», чтобы проверить ленту сейчас.
        </p>
        <button
          type="button"
          class="news-tab__retry-btn"
          :disabled="newsStore.isLoading || newsStore.isRefreshing"
          @click="handleRefresh"
        >
          Обновить ленту
        </button>
      </div>

      <div v-else-if="showList" class="news-tab__content">
        <p
          v-if="newsStore.error"
          class="news-tab__inline-error"
          role="status"
          aria-live="polite"
        >
          {{ newsStore.error }}
        </p>

        <ul class="news-tab__list" aria-label="Список реальных новостей">
          <li v-for="item in newsStore.items" :key="item.id" class="news-tab__item">
            <article class="news-card" :aria-label="itemAriaLabel(item)">
              <div class="news-card__top">
                <div class="news-card__source">
                  <span class="news-card__source-avatar" aria-hidden="true">
                    {{ sourceInitial(item.source_name) }}
                  </span>
                  <div class="news-card__source-meta">
                    <p class="news-card__source-name">
                      <span class="sr-only">Источник: </span>{{ item.source_name }}
                    </p>
                    <p class="news-card__date-wrap">
                      <span class="sr-only">{{ datePrefix(item) }}: </span>
                      <time
                        class="news-card__date"
                        :datetime="displayDateIso(item)"
                      >{{ displayDate(item) }}</time>
                    </p>
                  </div>
                </div>

                <div class="news-card__badges" aria-label="Метки новости">
                  <span class="news-card__badge news-card__badge--real">Реальная новость</span>
                  <span class="news-card__badge news-card__badge--scope">{{ scopeLabel(item.scope) }}</span>
                </div>
              </div>

              <h3 class="news-card__title">{{ item.title }}</h3>

              <p v-if="item.summary" class="news-card__summary">{{ item.summary }}</p>

              <div class="news-card__footer">
                <a
                  class="news-card__source-link"
                  :href="item.original_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  :aria-label="`Открыть оригинал: ${item.title} (откроется в новой вкладке)`"
                >
                  <span>Читать источник</span>
                  <svg
                    class="news-card__link-icon"
                    width="14"
                    height="14"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1.8"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M7 17 17 7" />
                    <path d="M7 7h10v10" />
                  </svg>
                  <span class="sr-only">(откроется в новой вкладке)</span>
                </a>

                <p class="news-card__origin-note" aria-hidden="true">
                  Оригинальный источник
                </p>
              </div>
            </article>
          </li>
        </ul>
      </div>
    </template>
  </section>
</template>
<style scoped>
.news-tab {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding: var(--space-xl) var(--space-lg);
  min-width: 0;
  color: var(--color-on-surface);
}

.news-tab__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-lg);
}

.news-tab__title-wrap {
  min-width: 0;
  flex: 1;
}

.news-tab__eyebrow {
  margin: 0 0 4px;
  font: 500 11px/16px var(--font-mono);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.news-tab__title-row {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.news-tab__title {
  margin: 0;
  font: 600 24px/32px var(--font-heading);
  color: var(--color-on-surface);
}

.news-tab__count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 24px;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background: var(--color-surface-container);
  border: 1px solid var(--color-outline-variant);
  font: 500 11px/16px var(--font-mono);
  color: var(--color-on-surface-variant);
  flex: none;
}

.news-tab__subtitle {
  margin: 6px 0 0;
  max-width: 62ch;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.news-tab__actions {
  flex: none;
  display: flex;
  align-items: flex-start;
}

.news-tab__refresh-btn,
.news-tab__retry-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 10px 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-outline);
  background: var(--color-surface);
  color: var(--color-on-surface);
  font: 500 13px/18px var(--font-sans);
  cursor: pointer;
  transition:
    background-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    border-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    color var(--duration-short4, 200ms) var(--ease-standard, ease),
    opacity var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.news-tab__refresh-btn:hover:not(:disabled),
.news-tab__retry-btn:hover:not(:disabled) {
  background: var(--color-surface-container);
  border-color: var(--color-on-surface-variant);
}

.news-tab__refresh-btn:focus-visible,
.news-tab__retry-btn:focus-visible,
.news-card__source-link:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.news-tab__refresh-btn:disabled,
.news-tab__retry-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.news-tab__refresh-icon {
  flex: none;
  color: var(--color-primary);
}

.news-tab__refresh-icon--spinning {
  animation: news-tab-spin 900ms linear infinite;
}

.news-tab__notice {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface-container-low);
}

.news-tab__notice-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  margin-top: 1px;
  color: var(--color-primary);
}

.news-tab__notice-text {
  margin: 0;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.news-tab__notice-strong {
  font-weight: 600;
  color: var(--color-on-surface);
}

/* Loading skeleton */
.news-tab__loading {
  min-width: 0;
}

.news-tab__skeleton-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.news-tab__skeleton-item {
  padding: var(--space-lg);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface);
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.news-tab__skeleton-line {
  display: block;
  height: 10px;
  border-radius: var(--radius-pill);
  background: linear-gradient(
    90deg,
    var(--color-surface-container) 0%,
    var(--color-surface-container-high) 50%,
    var(--color-surface-container) 100%
  );
  background-size: 200% 100%;
  animation: news-tab-shimmer 1.4s ease-in-out infinite;
}

.news-tab__skeleton-line--meta {
  width: 42%;
}

.news-tab__skeleton-line--title {
  width: 78%;
  height: 14px;
}

.news-tab__skeleton-line--body {
  width: 100%;
  height: 10px;
}

.news-tab__skeleton-line--link {
  width: 28%;
  margin-top: 4px;
}

/* States */
.news-tab__state {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
  padding: var(--space-xl) var(--space-lg);
  border-radius: var(--radius-md);
  border: 1px dashed var(--color-outline-variant);
  background: var(--color-surface-container-low);
}

.news-tab__state--error {
  border-style: solid;
  border-color: var(--color-error-soft-border);
  background: var(--color-error-soft);
}

.news-tab__state-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  margin-bottom: 4px;
  border-radius: var(--radius-sm);
  color: var(--color-on-surface-variant);
  background: var(--color-surface-container);
  border: 1px solid var(--color-outline-variant);
}

.news-tab__state-title {
  margin: 0;
  font: 600 16px/24px var(--font-heading);
  color: var(--color-on-surface);
}

.news-tab__state--error .news-tab__state-title {
  color: var(--color-error);
}

.news-tab__state-body {
  margin: 0;
  max-width: 60ch;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.news-tab__state--error .news-tab__state-body {
  color: var(--color-on-surface);
}

.news-tab__retry-btn {
  margin-top: 6px;
}

/* Content / list */
.news-tab__content {
  min-width: 0;
}

.news-tab__inline-error {
  margin: 0 0 var(--space-sm);
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-error-soft-border);
  background: var(--color-error-soft);
  font: 400 13px/20px var(--font-sans);
  color: var(--color-error);
}

.news-tab__list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.news-tab__item {
  min-width: 0;
}

.news-card {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: var(--space-lg);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface);
  min-width: 0;
}

.news-card__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  min-width: 0;
}

.news-card__source {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  min-width: 0;
}

.news-card__source-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  flex: none;
  border-radius: 10px;
  background: var(--color-surface-container-high);
  border: 1px solid var(--color-outline-variant);
  font: 600 13px/1 var(--font-heading);
  color: var(--color-primary);
}

.news-card__source-meta {
  min-width: 0;
  padding-top: 1px;
}

.news-card__source-name {
  margin: 0;
  font: 500 14px/20px var(--font-sans);
  color: var(--color-on-surface);
  overflow-wrap: anywhere;
}

.news-card__date-wrap {
  margin: 2px 0 0;
}

.news-card__date {
  display: inline-block;
  font: 400 12px/18px var(--font-mono);
  color: var(--color-on-surface-muted);
}

.news-card__badges {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  justify-content: flex-end;
  flex: none;
  max-width: 45%;
}

.news-card__badge {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  padding: 3px 10px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--color-outline-variant);
  font: 500 11px/16px var(--font-sans);
  white-space: nowrap;
}

.news-card__badge--real {
  color: var(--color-primary);
  background: var(--color-surface-container-low);
  border-color: var(--color-outline-variant);
}

.news-card__badge--scope {
  color: var(--color-on-surface-variant);
  background: var(--color-surface-container);
}

.news-card__title {
  margin: 0;
  font: 600 20px/28px var(--font-heading);
  color: var(--color-on-surface);
  overflow-wrap: break-word;
}

.news-card__summary {
  margin: 0;
  font: 400 14px/22px var(--font-sans);
  color: var(--color-on-surface-variant);
  overflow-wrap: break-word;
  white-space: pre-line;
}

.news-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-md);
  padding-top: 4px;
  border-top: 1px solid var(--color-divider);
  min-width: 0;
}

.news-card__source-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 36px;
  padding: 6px 0;
  font: 500 14px/20px var(--font-sans);
  color: var(--color-primary);
  text-decoration: none;
  max-width: 100%;
}

.news-card__source-link:hover {
  color: var(--color-primary-pressed);
  text-decoration: underline;
  text-underline-offset: 3px;
}

.news-card__link-icon {
  flex: none;
}

.news-card__origin-note {
  margin: 0;
  font: 400 11px/16px var(--font-mono);
  color: var(--color-on-surface-muted);
  white-space: nowrap;
  flex: none;
}

.sr-only {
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

@keyframes news-tab-spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

@keyframes news-tab-shimmer {
  0% {
    background-position: 100% 0;
  }
  100% {
    background-position: -100% 0;
  }
}

@media (max-width: 720px) {
  .news-tab {
    padding: var(--space-lg) var(--space-md);
  }

  .news-tab__header {
    flex-direction: column;
    align-items: stretch;
  }

  .news-tab__actions {
    align-items: stretch;
  }

  .news-tab__refresh-btn {
    justify-content: center;
    width: 100%;
  }

  .news-card {
    padding: var(--space-md);
  }

  .news-card__top {
    flex-direction: column;
    align-items: flex-start;
  }

  .news-card__badges {
    max-width: 100%;
    justify-content: flex-start;
  }

  .news-card__title {
    font-size: 18px;
    line-height: 26px;
  }

  .news-card__footer {
    flex-direction: column;
    align-items: flex-start;
  }

  .news-card__origin-note {
    white-space: normal;
  }
}

@media (prefers-reduced-motion: reduce) {
  .news-tab__refresh-icon--spinning,
  .news-tab__skeleton-line {
    animation: none;
  }

  .news-tab__refresh-btn,
  .news-tab__retry-btn,
  .news-card__source-link {
    transition: none;
  }
}

/* Sources management (per selected character) */
.news-tab__sources {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding: var(--space-lg);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface);
}

.news-tab__sources-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
}

.news-tab__sources-title {
  margin: 0;
  font: 600 16px/22px var(--font-sans);
  color: var(--color-on-surface);
}

.news-tab__sources-subtitle {
  margin: 4px 0 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.news-tab__secondary-btn,
.news-tab__small-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 36px;
  padding: 7px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-outline);
  background: var(--color-surface);
  color: var(--color-on-surface);
  font: 500 12px/16px var(--font-sans);
  cursor: pointer;
}

.news-tab__small-btn {
  min-height: 36px;
  padding: 7px 10px;
}

@media (max-width: 720px) {
  .news-tab__small-btn {
    /* Touch-friendly target on phones. */
    min-height: 44px;
    padding: 10px 12px;
  }
}

.news-tab__secondary-btn:hover:not(:disabled),
.news-tab__small-btn:hover:not(:disabled) {
  background: var(--color-surface-container);
}

.news-tab__secondary-btn:disabled,
.news-tab__small-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.news-tab__small-btn--danger {
  color: var(--color-error, #b3261e);
  border-color: var(--color-error-soft-border, var(--color-outline));
}

.news-tab__source-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  padding: var(--space-md);
  border-radius: var(--radius-md);
  background: var(--color-surface-container-low);
  border: 1px solid var(--color-outline-variant);
}

.news-tab__form-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 180px;
  gap: var(--space-md);
}

.news-tab__field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.news-tab__field--wide {
  grid-column: 1 / -1;
}

.news-tab__field-label {
  font: 500 12px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.news-tab__input {
  min-height: 40px;
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-outline);
  background: var(--color-surface);
  color: var(--color-on-surface);
  font: 400 13px/18px var(--font-sans);
}

.news-tab__input:focus-visible,
.news-tab__secondary-btn:focus-visible,
.news-tab__small-btn:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.news-tab__checkbox-field {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font: 400 13px/18px var(--font-sans);
  color: var(--color-on-surface);
}

.news-tab__form-error {
  margin: 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-error, #b3261e);
}

.news-tab__form-actions {
  display: flex;
  gap: var(--space-sm);
  flex-wrap: wrap;
}

.news-tab__sources-empty {
  margin: 0;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.news-tab__sources-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.news-tab__source-item {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  padding: var(--space-md);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface-container-low);
}

.news-tab__source-main {
  min-width: 0;
  flex: 1;
}

.news-tab__source-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.news-tab__source-name {
  margin: 0;
  font: 600 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.news-tab__source-badge,
.news-tab__source-status {
  display: inline-flex;
  align-items: center;
  min-height: 22px;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface);
  font: 500 11px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.news-tab__source-badge--enabled {
  color: var(--color-primary);
}

.news-tab__source-badge--disabled {
  opacity: 0.8;
}

.news-tab__source-status--ok {
  color: var(--color-primary);
}

.news-tab__source-status--error {
  color: var(--color-error, #b3261e);
}

.news-tab__source-url {
  margin: 6px 0 0;
  font: 400 12px/18px var(--font-mono);
  color: var(--color-on-surface-variant);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.news-tab__source-meta {
  margin: 6px 0 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.news-tab__source-error-text {
  color: var(--color-error, #b3261e);
}

.news-tab__source-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  flex: none;
}

@media (max-width: 720px) {
  .news-tab__form-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .news-tab__source-item {
    flex-direction: column;
  }
}
</style>
