<script setup lang="ts">
defineProps<{
  /** User-safe informational body text (shown as-is). */
  message: string
  /** Short heading shown above the message. */
  title?: string
}>()

const emit = defineEmits<{
  dismiss: []
}>()

function onDismiss(): void {
  emit('dismiss')
}
</script>

<template>
  <div class="info-banner" role="status">
    <span class="info-banner__icon" aria-hidden="true">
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
        <line x1="12" y1="16" x2="12" y2="12" />
        <line x1="12" y1="8" x2="12.01" y2="8" />
      </svg>
    </span>

    <div class="info-banner__copy">
      <b class="info-banner__title type-label-large">{{ title ?? 'Оценка эмоций недоступна' }}</b>
      <p class="info-banner__message type-body-small">{{ message }}</p>
    </div>

    <button
      type="button"
      class="info-banner__dismiss"
      aria-label="Закрыть"
      @click="onDismiss"
    >
      Закрыть
    </button>
  </div>
</template>

<style scoped>
.info-banner {
  display: flex;
  align-items: center;
  gap: 11px;
  max-width: 92%;
  padding: var(--space-md);
  border: 1px solid var(--color-info);
  border-radius: var(--radius-md);
  background: var(--color-info-container);
  color: var(--color-on-surface);
}

.info-banner__icon {
  flex: none;
  display: grid;
  place-items: center;
  color: var(--color-info);
}

.info-banner__copy {
  flex: 1;
  min-width: 0;
}

.info-banner__title {
  display: block;
  margin: 0;
  color: var(--color-info);
}

.info-banner__message {
  display: block;
  margin: var(--space-xxs) 0 0;
  color: var(--color-on-surface);
}

.info-banner__dismiss {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 32px;
  min-width: 72px;
  padding: 5px 10px;
  border: 1px solid var(--color-outline);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-info);
  font: 600 12px/16px var(--font-sans);
  letter-spacing: 0.2px;
  white-space: nowrap;
  cursor: pointer;
}

.info-banner__dismiss:hover {
  background: var(--color-surface2);
}

.info-banner__dismiss:focus-visible {
  outline: 2px solid var(--color-info);
  outline-offset: 2px;
}
</style>
