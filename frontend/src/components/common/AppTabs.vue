<script setup lang="ts">
export interface AppTabItem {
  id: string
  label: string
  disabled?: boolean
}

withDefaults(
  defineProps<{
    tabs: AppTabItem[]
    modelValue: string
    ariaLabel?: string
  }>(),
  {
    ariaLabel: 'Разделы',
  },
)

const emit = defineEmits<{
  'update:modelValue': [id: string]
}>()

function selectTab(tab: AppTabItem): void {
  if (tab.disabled) return
  emit('update:modelValue', tab.id)
}
</script>

<template>
  <div class="app-tabs">
    <div class="app-tabs__list" role="tablist" :aria-label="ariaLabel">
      <button
        v-for="tab in tabs"
        :id="`tab-${tab.id}`"
        :key="tab.id"
        role="tab"
        type="button"
        class="app-tabs__tab"
        :class="{ 'app-tabs__tab--active': modelValue === tab.id }"
        :aria-selected="modelValue === tab.id"
        :aria-controls="`tabpanel-${tab.id}`"
        :tabindex="modelValue === tab.id ? 0 : -1"
        :disabled="tab.disabled"
        @click="selectTab(tab)"
      >
        <span class="app-tabs__label">{{ tab.label }}</span>
      </button>
    </div>

    <div class="app-tabs__panels">
      <section
        v-for="tab in tabs"
        :id="`tabpanel-${tab.id}`"
        :key="tab.id"
        role="tabpanel"
        class="app-tabs__panel"
        :class="{ 'app-tabs__panel--active': modelValue === tab.id }"
        :aria-labelledby="`tab-${tab.id}`"
        :hidden="modelValue !== tab.id"
        :tabindex="modelValue === tab.id ? 0 : -1"
      >
        <slot :name="tab.id" :tab="tab" :active="modelValue === tab.id">
          <slot name="panel" :tab="tab" :active="modelValue === tab.id">
            <div class="app-tabs__placeholder">
              <p class="app-tabs__placeholder-title">{{ tab.label }}</p>
              <p class="app-tabs__placeholder-text">Раздел появится здесь.</p>
            </div>
          </slot>
        </slot>
      </section>
    </div>
  </div>
</template>

<style scoped>
.app-tabs {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.app-tabs__list {
  display: flex;
  align-items: flex-end;
  gap: var(--space-xs);
  padding: 0 var(--space-lg);
  border-bottom: 1px solid var(--color-divider);
  background: var(--color-surface);
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: thin;
}

.app-tabs__tab {
  position: relative;
  flex: 0 0 auto;
  min-height: 48px;
  padding: 12px 4px;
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

.app-tabs__tab:hover {
  color: var(--color-on-surface);
  background: color-mix(in srgb, var(--color-on-surface) 5%, transparent);
}

.app-tabs__tab:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: -2px;
  border-radius: var(--radius-xs);
}

.app-tabs__tab--active {
  color: var(--color-primary);
  border-bottom-color: var(--color-primary);
  font-weight: 600;
}

.app-tabs__tab:disabled {
  opacity: 0.38;
  cursor: not-allowed;
}

.app-tabs__label {
  display: inline-block;
}

.app-tabs__panels {
  min-width: 0;
  min-height: 0;
  flex: 1;
}

.app-tabs__panel {
  min-width: 0;
  min-height: 0;
}

.app-tabs__panel[hidden] {
  display: none !important;
}

.app-tabs__panel:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: -2px;
  border-radius: var(--radius-xs);
}

.app-tabs__placeholder {
  padding: var(--space-xl) var(--space-lg);
  color: var(--color-on-surface-variant);
}

.app-tabs__placeholder-title {
  margin: 0 0 var(--space-xs);
  font: 600 16px/24px var(--font-heading);
  color: var(--color-on-surface);
}

.app-tabs__placeholder-text {
  margin: 0;
  font: 400 14px/21px var(--font-sans);
}

@media (max-width: 720px) {
  .app-tabs__list {
    padding: 0 var(--space-md);
    gap: 2px;
  }

  .app-tabs__tab {
    padding-inline: 6px;
    font-size: 13px;
  }
}
</style>
