<script setup lang="ts">
import { computed } from 'vue'

/**
 * Timeline card for chat (US1 / T023, T026).
 *
 * - Real news (is_fiction !== true): shows source metadata and an original-source link.
 * - Fiction story (is_fiction === true): visibly labeled "Вымысел" and styled as a
 *   fictional story. It MUST NOT use real-source news styling or present a real-news link.
 */
export interface NewsCardItem {
  id?: string
  title?: string | null
  summary?: string | null
  content?: string
  /** Source/display name (e.g. "Калининград.Ru"). Real news only. */
  source_name?: string | null
  /** Original source URL (canonical field for timeline items). Real news only. */
  source_url?: string | null
  /** Fallback URL field name used by some API shapes. Real news only. */
  original_url?: string | null
  created_at?: string
  /** False for real news; true for fictional character stories. */
  is_fiction?: boolean | null
}

const props = defineProps<{
  item: NewsCardItem
}>()

const isFiction = computed(() => props.item.is_fiction === true)

const sourceName = computed(() => {
  const name = props.item.source_name?.trim()
  return name && name.length > 0 ? name : 'Источник не указан'
})

const originalUrl = computed(() => {
  // Fiction must never be presented as real sourced news.
  if (isFiction.value) return null
  const raw = (props.item.source_url ?? props.item.original_url ?? '').trim()
  return raw.length > 0 ? raw : null
})

const title = computed(() => {
  const value = props.item.title?.trim()
  if (value) return value
  const content = props.item.content?.trim()
  if (content) return content
  return isFiction.value ? 'История персонажа' : 'Новость без заголовка'
})

const summary = computed(() => {
  const value = props.item.summary?.trim()
  if (value && value !== title.value) return value

  // If title came from an explicit title field, content can be used as a snippet.
  const explicitTitle = props.item.title?.trim()
  const content = props.item.content?.trim()
  if (explicitTitle && content && content !== explicitTitle) {
    return content
  }
  return null
})

const timeLabel = computed(() => {
  const raw = props.item.created_at
  if (!raw) return ''
  const date = new Date(raw)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleString('ru-RU', {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
})

const ariaLabel = computed(() => {
  if (isFiction.value) {
    const parts = ['Вымысел', 'личная история']
    if (timeLabel.value) parts.push(timeLabel.value)
    parts.push(title.value)
    return parts.join('. ')
  }
  const parts = ['Новость', `Источник: ${sourceName.value}`]
  if (timeLabel.value) parts.push(timeLabel.value)
  parts.push(title.value)
  return parts.join('. ')
})

const sourceLinkLabel = computed(() => `Открыть оригинал: ${sourceName.value}`)

const sourceLinkText = computed(() => `Оригинал на ${sourceName.value}`)
</script>

<template>
  <article
    class="news-card"
    :class="isFiction ? 'news-card--fiction' : 'news-card--real'"
    :aria-label="ariaLabel"
    :data-message-kind="isFiction ? 'story' : 'news_card'"
    :data-fiction="isFiction ? 'true' : 'false'"
  >
    <header class="news-card__header">
      <template v-if="isFiction">
        <p class="news-card__eyebrow">
          <span class="news-card__badge news-card__badge--fiction">Вымысел</span>
          <span class="news-card__badge-sep" aria-hidden="true">•</span>
          <span class="news-card__badge-note news-card__badge-note--fiction">личная история</span>
        </p>

        <p class="news-card__meta">
          <span class="news-card__fiction-origin">Это вымышленная история персонажа, не новость.</span>
          <time
            v-if="timeLabel"
            class="news-card__time"
            :datetime="item.created_at"
          >
            {{ timeLabel }}
          </time>
        </p>
      </template>

      <template v-else>
        <p class="news-card__eyebrow">
          <span class="news-card__badge">Новость</span>
          <span class="news-card__badge-sep" aria-hidden="true">•</span>
          <span class="news-card__badge-note">реальный источник</span>
        </p>

        <p class="news-card__meta">
          <span class="news-card__source">
            <span class="news-card__meta-label">Источник:</span>
            <span class="news-card__source-name">{{ sourceName }}</span>
          </span>
          <time
            v-if="timeLabel"
            class="news-card__time"
            :datetime="item.created_at"
          >
            {{ timeLabel }}
          </time>
        </p>
      </template>
    </header>

    <div class="news-card__body">
      <h3 class="news-card__title">{{ title }}</h3>
      <p v-if="summary" class="news-card__summary" :class="{ 'news-card__summary--fiction': isFiction }">
        {{ summary }}
      </p>
    </div>

    <footer v-if="!isFiction" class="news-card__footer">
      <a
        v-if="originalUrl"
        class="news-card__source-link"
        :href="originalUrl"
        target="_blank"
        rel="noopener noreferrer"
        :aria-label="sourceLinkLabel"
        :title="sourceLinkLabel"
      >
        <span class="news-card__source-link-text">{{ sourceLinkText }}</span>
        <svg
          class="news-card__external-icon"
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
          focusable="false"
        >
          <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
          <path d="M15 3h6v6" />
          <path d="M10 14 21 3" />
        </svg>
      </a>
      <p v-else class="news-card__source-missing" role="status">
        Ссылка на оригинал недоступна
      </p>
    </footer>
  </article>
</template>

<style scoped>
.news-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  max-width: 94%;
  margin-right: auto;
  padding: var(--space-md);
  border-radius: var(--radius-md);
  color: var(--color-on-surface);
}

/* Real news card: neutral surface with source accent. */
.news-card--real {
  background: var(--color-surface);
  border: 1px solid var(--color-outline-variant);
  border-left: 3px solid var(--color-primary);
}

/* Fiction story: visually distinct from real news (no news/source styling). */
.news-card--fiction {
  background: var(--color-fiction-bg);
  border: 1px dashed var(--color-fiction-line);
  border-left: 1px dashed var(--color-fiction-line);
}

.news-card__header {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
}

.news-card__eyebrow {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  margin: 0;
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 1.2px;
  text-transform: uppercase;
}

.news-card__badge {
  color: var(--color-news);
}

.news-card__badge--fiction {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  color: var(--color-fiction);
  background: var(--color-fiction-container);
  border: 1px solid color-mix(in srgb, var(--color-fiction-line) 55%, transparent);
  letter-spacing: 0.6px;
}

.news-card__badge-sep {
  color: var(--color-on-surface-variant);
  letter-spacing: normal;
  text-transform: none;
}

.news-card__badge-note {
  color: var(--color-on-surface-variant);
  font-weight: 500;
  letter-spacing: 0.2px;
  text-transform: none;
}

.news-card__badge-note--fiction {
  color: var(--color-on-surface-variant);
}

.news-card__fiction-origin {
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.news-card__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--space-xs) var(--space-sm);
  margin: 0;
  color: var(--color-on-surface-variant);
}

.news-card__source {
  display: inline-flex;
  align-items: baseline;
  gap: 4px;
  min-width: 0;
}

.news-card__meta-label {
  font: 500 10px/14px var(--font-mono);
  letter-spacing: 0.4px;
}

.news-card__source-name {
  font: 600 12px/16px var(--font-sans);
  color: var(--color-on-surface);
  overflow-wrap: anywhere;
}

.news-card__time {
  font: 500 10px/14px var(--font-mono);
  letter-spacing: 0.4px;
  color: var(--color-on-surface-variant);
}

.news-card__body {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  min-width: 0;
}

.news-card__title {
  margin: 0;
  font: 600 14px/20px var(--font-heading);
  letter-spacing: 0;
  color: var(--color-on-surface);
  overflow-wrap: anywhere;
}

.news-card__summary {
  margin: 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.news-card__summary--fiction {
  font-family: var(--font-heading);
  font-style: italic;
  font-size: 13px;
  line-height: 22px;
  color: var(--color-on-surface);
}

.news-card__footer {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: var(--space-sm);
  padding-top: 2px;
}

.news-card__source-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 24px;
  font: 600 12px/16px var(--font-sans);
  color: var(--color-primary);
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 2px;
  border-radius: 4px;
  overflow-wrap: anywhere;
}

.news-card__source-link:hover {
  color: var(--color-primary-pressed);
}

.news-card__source-link:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.news-card__external-icon {
  flex: 0 0 auto;
}

.news-card__source-missing {
  margin: 0;
  font: 500 12px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

@media (max-width: 768px) {
  .news-card {
    max-width: 100%;
  }
}
</style>
