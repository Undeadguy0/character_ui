<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

import CharacterForm from './CharacterForm.vue'
import type {
  Character,
  CharacterCreateRequest,
  CharacterUpdateRequest,
} from '@/types/character'

const props = withDefaults(
  defineProps<{
    mode: 'create' | 'edit'
    initialCharacter?: Character | null
    busy?: boolean
    error?: string | null
  }>(),
  {
    initialCharacter: null,
    busy: false,
    error: null,
  },
)

const emit = defineEmits<{
  submit: [payload: CharacterCreateRequest | CharacterUpdateRequest]
  close: []
}>()

const dialogRef = ref<HTMLElement | null>(null)
const previouslyFocused = ref<HTMLElement | null>(null)

const title = props.mode === 'edit' ? 'Редактирование персонажа' : 'Новый персонаж'

/** Close only when the click started and ended on the backdrop itself. */
function onBackdropPointerDown(event: MouseEvent): void {
  if (event.target === event.currentTarget) emit('close')
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.stopPropagation()
    emit('close')
    return
  }
  if (event.key !== 'Tab' || !dialogRef.value) return

  // Keep focus inside the dialog while it is open.
  const focusable = dialogRef.value.querySelectorAll<HTMLElement>(
    'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
  )
  if (focusable.length === 0) return
  const first = focusable[0]
  const last = focusable[focusable.length - 1]
  const active = document.activeElement

  if (event.shiftKey && (active === first || !dialogRef.value.contains(active))) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && active === last) {
    event.preventDefault()
    first.focus()
  }
}

onMounted(() => {
  previouslyFocused.value = document.activeElement as HTMLElement | null
  document.addEventListener('keydown', onKeydown)
  document.body.style.overflow = 'hidden'
  // Focus the first field so keyboard users land inside the dialog.
  requestAnimationFrame(() => {
    const firstField = dialogRef.value?.querySelector<HTMLElement>('input[name="name"]')
    ;(firstField ?? dialogRef.value)?.focus()
  })
})

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
  previouslyFocused.value?.focus?.()
})
</script>

<template>
  <Teleport to="body">
    <div
      class="character-form-dialog"
      @pointerdown="onBackdropPointerDown"
    >
      <div
        ref="dialogRef"
        class="character-form-dialog__panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="character-form-dialog-title"
        tabindex="-1"
      >
        <header class="character-form-dialog__header">
          <div class="character-form-dialog__heading">
            <p class="character-form-dialog__eyebrow">Персонаж</p>
            <h2 id="character-form-dialog-title" class="character-form-dialog__title">
              {{ title }}
            </h2>
            <p class="character-form-dialog__subtitle">
              Имя обязательно. Остальные поля — мета, лор, место и друзья — можно
              заполнить сейчас или позже.
            </p>
          </div>
          <button
            type="button"
            class="character-form-dialog__close"
            aria-label="Закрыть редактор персонажа"
            @click="emit('close')"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              aria-hidden="true"
            >
              <path d="M6 6l12 12M18 6 6 18" />
            </svg>
          </button>
        </header>

        <div class="character-form-dialog__body">
          <CharacterForm
            :mode="mode"
            :initial-character="initialCharacter"
            :busy="busy"
            :error="error"
            :show-header="false"
            @submit="emit('submit', $event)"
            @cancel="emit('close')"
          />
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.character-form-dialog {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: grid;
  place-items: center;
  padding: var(--space-lg);
  background: color-mix(in srgb, var(--color-scrim) 55%, transparent);
  overflow: auto;
}

.character-form-dialog__panel {
  display: flex;
  flex-direction: column;
  width: min(100%, 980px);
  max-height: min(92vh, 100%);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-lg);
  background: var(--color-surface);
  color: var(--color-on-surface);
  box-shadow: 0 24px 60px rgba(16, 13, 10, 0.28);
  outline: none;
}

.character-form-dialog__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  padding: var(--space-lg) var(--space-lg) var(--space-md);
  border-bottom: 1px solid var(--color-divider);
}

.character-form-dialog__heading {
  min-width: 0;
}

.character-form-dialog__eyebrow {
  margin: 0;
  font: 500 12px/16px var(--font-sans);
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.character-form-dialog__title {
  margin: 2px 0 0;
  font: 600 24px/32px var(--font-heading);
  color: var(--color-on-surface);
}

.character-form-dialog__subtitle {
  margin: 6px 0 0;
  max-width: 60ch;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-form-dialog__close {
  flex: none;
  display: inline-grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-full);
  background: var(--color-surface2);
  color: var(--color-on-surface-variant);
  cursor: pointer;
}

.character-form-dialog__close:hover {
  color: var(--color-on-surface);
  border-color: var(--color-outline);
}

.character-form-dialog__close:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.character-form-dialog__body {
  flex: 1;
  min-height: 0;
  overflow: auto;
  /* Padding lives on the form so the sticky action bar can align to the edge. */
  padding: 0;
}

@media (max-width: 720px) {
  .character-form-dialog {
    padding: 0;
    place-items: stretch;
  }

  .character-form-dialog__panel {
    width: 100%;
    max-height: none;
    height: 100vh;
    height: 100dvh;
    border-radius: 0;
    border: 0;
  }

  .character-form-dialog__header {
    padding: var(--space-md);
  }

  .character-form-dialog__body {
    padding: 0;
  }
}

@media (prefers-reduced-motion: no-preference) {
  .character-form-dialog__panel {
    animation: character-form-dialog-in 160ms var(--ease-standard, ease-out);
  }

  @keyframes character-form-dialog-in {
    from {
      opacity: 0;
      transform: translateY(8px) scale(0.99);
    }
    to {
      opacity: 1;
      transform: none;
    }
  }
}
</style>
