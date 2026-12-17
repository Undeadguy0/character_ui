<script setup lang="ts">
/**
 * Top-level section navigation.
 *
 * A standalone tablist (not `AppTabs`) so the navigation and the page content
 * can both exist without duplicating element ids or tabpanel markup.
 */
export interface AppNavItem {
  id: string
  label: string
  disabled?: boolean
}

const props = withDefaults(
  defineProps<{
    items: AppNavItem[]
    modelValue: string
    ariaLabel?: string
  }>(),
  {
    ariaLabel: 'Разделы приложения',
  },
)

const emit = defineEmits<{
  'update:modelValue': [id: string]
}>()

function select(item: AppNavItem): void {
  if (item.disabled || item.id === props.modelValue) return
  emit('update:modelValue', item.id)
}
</script>

<template>
  <nav class="app-nav" :aria-label="ariaLabel">
    <div class="app-nav__list" role="tablist" :aria-label="ariaLabel">
      <button
        v-for="item in items"
        :key="item.id"
        type="button"
        role="tab"
        class="app-nav__tab"
        :class="{ 'app-nav__tab--active': item.id === modelValue }"
        :aria-selected="item.id === modelValue"
        :tabindex="item.id === modelValue ? 0 : -1"
        :disabled="item.disabled"
        @click="select(item)"
      >
        {{ item.label }}
      </button>
    </div>
  </nav>
</template>

<style scoped>
.app-nav {
  flex: none;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-divider);
}

.app-nav__list {
  display: flex;
  align-items: stretch;
  gap: var(--space-xs);
  width: min(100%, 1680px);
  margin: 0 auto;
  padding: 0 var(--space-lg);
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: thin;
}

.app-nav__tab {
  position: relative;
  flex: 0 0 auto;
  min-height: 48px;
  padding: 12px 8px;
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--color-on-surface-variant);
  font: 500 14px/20px var(--font-sans);
  white-space: nowrap;
  cursor: pointer;
  touch-action: manipulation;
  transition:
    color var(--duration-short4, 200ms) var(--ease-standard, ease),
    border-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    background-color var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.app-nav__tab:hover:not(:disabled) {
  color: var(--color-on-surface);
  background: color-mix(in srgb, var(--color-on-surface) 5%, transparent);
}

.app-nav__tab:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: -2px;
  border-radius: var(--radius-xs);
}

.app-nav__tab--active {
  color: var(--color-primary);
  border-bottom-color: var(--color-primary);
  font-weight: 600;
}

.app-nav__tab:disabled {
  opacity: 0.38;
  cursor: not-allowed;
}

@media (max-width: 720px) {
  .app-nav__list {
    padding: 0 var(--space-md);
    gap: 2px;
  }

  .app-nav__tab {
    /* Keep a comfortable touch target: at least 44px in both directions. */
    min-width: 44px;
    min-height: 44px;
    padding: 10px 12px;
    font-size: 13px;
  }
}
</style>
