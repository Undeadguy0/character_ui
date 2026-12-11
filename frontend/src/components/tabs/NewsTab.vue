<script setup lang="ts">
import { computed, onMounted } from 'vue'

import { useNewsStore } from '@/stores/news'
import type { NewsItem, NewsScope } from '@/types/news'

const newsStore = useNewsStore()

const hasItems = computed(() => newsStore.items.length > 0)
const showEmpty = computed(() => !newsStore.isLoading && !newsStore.error && !hasItems.value)
const showError = computed(() => !newsStore.isLoading && !!newsStore.error && !hasItems.value)
const showList = computed(() => hasItems.value)

const refreshLabel = computed(() =>
  newsStore.isRefreshing ? 'Обновляем…' : 'Обновить',
)

const itemCountLabel = computed(() => {
  const count = newsStore.items.length
  if (count === 0) return ''
  return String(count)
})

function scopeLabel(scope: NewsScope): string {
  return scope === 'city' ? 'Город' : 'Страна'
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

async function handleRefresh(): Promise<void> {
  try {
    await newsStore.refresh()
  } catch {
    // Store exposes a user-safe error message; keep the current list visible.
  }
}

async function loadInitial(): Promise<void> {
  try {
    await newsStore.loadItems()
  } catch {
    // Store exposes a user-safe error message.
  }
}

onMounted(() => {
  void loadInitial()
})
</script>

<template>
  <section class="news-tab" aria-label="Новости">
    <header class="news-tab__header">
      <div class="news-tab__title-wrap">
        <p class="news-tab__eyebrow">Реальные новости</p>
        <div class="news-tab__title-row">
          <h2 class="news-tab__title">Лента города</h2>
          <span v-if="itemCountLabel" class="news-tab__count" aria-label="Количество новостей">
            {{ itemCountLabel }}
          </span>
        </div>
        <p class="news-tab__subtitle">
          Новости из реальных RSS-источников. Это не вымышленные истории персонажа.
        </p>
      </div>

      <div class="news-tab__actions">
        <button
          type="button"
          class="news-tab__refresh-btn"
          :disabled="newsStore.isLoading || newsStore.isRefreshing"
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
  min-height: 40px;
  padding: 8px 14px;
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
</style>
