<script setup lang="ts">
import { computed, ref } from 'vue'

const props = withDefaults(
  defineProps<{
    /**
     * Блокирует ввод и отправку, пока идёт отправка или генерация ответа
     * (pending/streaming). После ошибки флаг должен быть false, чтобы поле
     * оставалось доступным для повтора.
     */
    disabled?: boolean
    placeholder?: string
  }>(),
  {
    disabled: false,
    placeholder: 'Написать сообщение…',
  },
)

const emit = defineEmits<{
  submit: [content: string]
}>()

const draft = ref('')

const canSubmit = computed(() => !props.disabled && draft.value.trim().length > 0)
const fieldLabel = computed(() => {
  const trimmed = props.placeholder.trim().replace(/[.…]+$/g, '').trim()
  return trimmed || 'Сообщение'
})

function submitDraft(): void {
  const content = draft.value.trim()
  if (!content || props.disabled) {
    return
  }
  emit('submit', content)
  draft.value = ''
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key !== 'Enter' || event.shiftKey) {
    return
  }
  event.preventDefault()
  submitDraft()
}
</script>

<template>
  <form class="chat-input" aria-label="Отправка сообщения" @submit.prevent="submitDraft">
    <label class="chat-input__label" for="chat-input-field">{{ fieldLabel }}</label>
    <textarea
      id="chat-input-field"
      v-model="draft"
      class="chat-input__field"
      rows="1"
      :placeholder="placeholder"
      :disabled="disabled"
      :aria-disabled="disabled"
      :aria-label="fieldLabel"
      enterkeyhint="send"
      autocomplete="off"
      @keydown="onKeydown"
    />
    <button
      type="submit"
      class="chat-input__send"
      :disabled="!canSubmit"
      :aria-disabled="!canSubmit"
      aria-label="Отправить сообщение"
      title="Отправить"
    >
      <svg
        class="chat-input__send-icon"
        width="17"
        height="17"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <line x1="22" y1="2" x2="11" y2="13" />
        <polygon points="22 2 15 22 11 13 2 9 22 2" />
      </svg>
    </button>
  </form>
</template>

<style scoped>
.chat-input {
  display: flex;
  align-items: flex-end;
  gap: 9px;
  padding: var(--space-md) var(--space-xl) var(--space-lg);
  border-top: 1px solid var(--color-divider);
  background: var(--color-surface);
}

.chat-input__label {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.chat-input__field {
  flex: 1;
  min-height: 40px;
  max-height: 120px;
  resize: none;
  padding: 10px var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
  color: var(--color-on-surface);
  font: 400 14px/21px var(--font-sans);
  letter-spacing: 0;
}

.chat-input__field::placeholder {
  color: var(--color-on-surface-variant);
}

.chat-input__field:hover:not(:disabled) {
  border-color: var(--color-on-surface-variant);
}

.chat-input__field:focus {
  outline: none;
  border-color: var(--color-primary);
  border-width: 2px;
  padding: 9px 11px;
}

.chat-input__field:disabled {
  opacity: 0.38;
  cursor: not-allowed;
}

.chat-input__send {
  flex: none;
  width: 40px;
  height: 40px;
  display: grid;
  place-items: center;
  border: none;
  border-radius: var(--radius-md);
  background: var(--color-primary);
  color: var(--color-on-primary);
  cursor: pointer;
}

.chat-input__send:hover:not(:disabled) {
  background: var(--color-primary-pressed);
}

.chat-input__send:disabled {
  opacity: 0.38;
  cursor: not-allowed;
}

.chat-input__send-icon {
  display: block;
}

@media (max-width: 720px) {
  .chat-input__send {
    width: 44px;
    height: 44px;
  }
}
</style>
