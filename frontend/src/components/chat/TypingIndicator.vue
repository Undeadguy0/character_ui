<script setup lang="ts">
withDefaults(
  defineProps<{
    /** Display name shown before «печатает…». */
    characterName?: string
  }>(),
  {
    characterName: 'Персонаж',
  },
)
</script>

<template>
  <div
    class="typing-indicator"
    role="status"
    aria-live="polite"
    aria-atomic="true"
    :aria-label="`${characterName} печатает…`"
  >
    <span class="typing-indicator__pill">
      <span class="typing-indicator__dots" aria-hidden="true">
        <i /><i /><i />
      </span>
      <span class="typing-indicator__label">{{ characterName }} печатает…</span>
    </span>
  </div>
</template>

<style scoped>
.typing-indicator {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.typing-indicator__pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: var(--space-xs) var(--space-sm);
  border-radius: var(--radius-full);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface2);
  color: var(--color-on-surface-variant);
  font: 400 12px/18px var(--font-sans);
  font-style: italic;
  letter-spacing: 0.1px;
}

.typing-indicator__dots {
  display: inline-flex;
  gap: 3px;
}

.typing-indicator__dots i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--color-primary);
  opacity: 0.35;
  animation: typing-blink var(--duration-typing-pulse) var(--ease-standard) infinite;
}

.typing-indicator__dots i:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator__dots i:nth-child(3) {
  animation-delay: 0.4s;
}

.typing-indicator__label {
  white-space: nowrap;
}

@keyframes typing-blink {
  0%,
  60%,
  100% {
    opacity: 0.25;
  }
  30% {
    opacity: 1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .typing-indicator__dots i {
    animation: none;
    opacity: 0.6;
  }
}
</style>
