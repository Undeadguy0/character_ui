<script setup lang="ts">
import { onMounted, ref } from 'vue'

withDefaults(
  defineProps<{
    /** User-safe error body text. */
    message: string
    /** Short error heading shown above the message. */
    title?: string
  }>(),
  {
    title: 'Не удалось получить ответ',
  },
)

const emit = defineEmits<{
  retry: []
}>()

const retryButton = ref<HTMLButtonElement | null>(null)

onMounted(() => {
  retryButton.value?.focus()
})

function onRetry(): void {
  emit('retry')
}
</script>

<template>
  <div class="error-banner" role="alert">
    <span class="error-banner__icon" aria-hidden="true">
      <svg
        width="17"
        height="17"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <circle cx="12" cy="12" r="10" />
        <line x1="12" y1="8" x2="12" y2="12" />
        <line x1="12" y1="16" x2="12.01" y2="16" />
      </svg>
    </span>

    <div class="error-banner__copy">
      <b class="error-banner__title type-label-large">{{ title }}</b>
      <p class="error-banner__message type-body-small">{{ message }}</p>
    </div>

    <button
      ref="retryButton"
      type="button"
      class="error-banner__retry"
      @click="onRetry"
    >
      <svg
        class="error-banner__retry-icon"
        width="13"
        height="13"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" />
        <path d="M21 3v5h-5" />
        <path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" />
        <path d="M3 21v-5h5" />
      </svg>
      Повторить
    </button>
  </div>
</template>

<style scoped>
.error-banner {
  display: flex;
  align-items: center;
  gap: 11px;
  max-width: 92%;
  padding: var(--space-md);
  border: 1px solid var(--color-error);
  border-radius: var(--radius-md);
  background: var(--color-error-container);
  color: var(--color-on-error-container);
}

.error-banner__icon {
  flex: none;
  display: grid;
  place-items: center;
  color: var(--color-error);
}

.error-banner__copy {
  flex: 1;
  min-width: 0;
}

.error-banner__title {
  display: block;
  margin: 0;
  color: var(--color-error);
}

.error-banner__message {
  display: block;
  margin: var(--space-xxs) 0 0;
  color: var(--color-on-error-container);
}

.error-banner__retry {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-xs);
  min-height: 32px;
  min-width: 88px;
  padding: 5px 10px;
  border: 1px solid var(--color-outline);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-primary);
  font: 600 12px/16px var(--font-sans);
  letter-spacing: 0.2px;
  white-space: nowrap;
  cursor: pointer;
}

.error-banner__retry:hover {
  background: var(--color-surface2);
}

.error-banner__retry:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.error-banner__retry-icon {
  display: block;
}
</style>
