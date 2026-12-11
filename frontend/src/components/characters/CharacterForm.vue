<script setup lang="ts">
import { computed, reactive, watch } from 'vue'

import type {
  Character,
  CharacterCreateRequest,
  CharacterFriendInput,
  CharacterUpdateRequest,
} from '@/types/character'

type FormMode = 'create' | 'edit'

interface FriendDraft {
  id?: string
  name: string
  relationship: string
  notes: string
}

interface CharacterFormDraft {
  name: string
  system_prompt: string
  backstory: string
  lore: string
  city: string
  country: string
  friends: FriendDraft[]
}

const props = withDefaults(
  defineProps<{
    mode: FormMode
    initialCharacter?: Character | null
    busy?: boolean
    error?: string | null
    /** Hide the built-in title block when the parent already renders one. */
    showHeader?: boolean
  }>(),
  {
    initialCharacter: null,
    busy: false,
    error: null,
    showHeader: true,
  },
)

const emit = defineEmits<{
  submit: [payload: CharacterCreateRequest | CharacterUpdateRequest]
  cancel: []
}>()

function emptyFriendDraft(): FriendDraft {
  return { name: '', relationship: '', notes: '' }
}

function normalizeOptional(value: string): string | null {
  const trimmed = value.trim()
  return trimmed ? trimmed : null
}

function draftFromCharacter(character: Character | null | undefined): CharacterFormDraft {
  if (!character) {
    return {
      name: '',
      system_prompt: '',
      backstory: '',
      lore: '',
      city: '',
      country: '',
      friends: [],
    }
  }

  return {
    name: character.name ?? '',
    system_prompt: character.system_prompt ?? '',
    backstory: character.backstory ?? '',
    lore: character.lore ?? '',
    city: character.city ?? '',
    country: character.country ?? '',
    friends: (character.friends ?? []).map((friend) => ({
      id: friend.id,
      name: friend.name ?? '',
      relationship: friend.relationship ?? '',
      notes: friend.notes ?? '',
    })),
  }
}

const draft = reactive<CharacterFormDraft>(draftFromCharacter(props.initialCharacter))

watch(
  () => props.initialCharacter,
  (character) => {
    const next = draftFromCharacter(character)
    draft.name = next.name
    draft.system_prompt = next.system_prompt
    draft.backstory = next.backstory
    draft.lore = next.lore
    draft.city = next.city
    draft.country = next.country
    draft.friends = next.friends
  },
  { immediate: true },
)

const nameTrimmed = computed(() => draft.name.trim())
const nameError = computed(() => {
  if (nameTrimmed.value.length > 0) return null
  return 'Имя обязательно.'
})

const canSubmit = computed(() => !props.busy && nameTrimmed.value.length > 0)

const title = computed(() =>
  props.mode === 'edit' ? 'Редактировать персонажа' : 'Новый персонаж',
)

const submitLabel = computed(() => {
  if (props.busy) return props.mode === 'edit' ? 'Сохраняю…' : 'Создаю…'
  return props.mode === 'edit' ? 'Сохранить изменения' : 'Создать персонажа'
})

function addFriend(): void {
  draft.friends.push(emptyFriendDraft())
}

function removeFriend(index: number): void {
  if (index < 0 || index >= draft.friends.length) return
  draft.friends.splice(index, 1)
}

function buildFriendsPayload(): CharacterFriendInput[] | undefined {
  const friends = draft.friends
    .map((friend) => {
      const name = friend.name.trim()
      const relationship = friend.relationship.trim()
      const notes = friend.notes.trim()
      if (!name && !relationship && !notes) return null
      const payload: CharacterFriendInput = {
        name,
        relationship,
        notes: notes ? notes : null,
      }
      if (friend.id) payload.id = friend.id
      return payload
    })
    .filter((friend): friend is CharacterFriendInput => friend !== null)

  return friends.length > 0 ? friends : []
}

function onSubmit(): void {
  if (!canSubmit.value) return

  const payload: CharacterCreateRequest | CharacterUpdateRequest = {
    name: nameTrimmed.value,
    system_prompt: draft.system_prompt.trim(),
    backstory: normalizeOptional(draft.backstory),
    lore: normalizeOptional(draft.lore),
    city: normalizeOptional(draft.city),
    country: normalizeOptional(draft.country),
    friends: buildFriendsPayload(),
  }

  emit('submit', payload)
}

function onCancel(): void {
  emit('cancel')
}
</script>

<template>
  <form class="character-form" novalidate @submit.prevent="onSubmit">
    <header v-if="showHeader" class="character-form__header">
      <p class="character-form__eyebrow">Персонаж</p>
      <h3 class="character-form__title">{{ title }}</h3>
      <p class="character-form__subtitle">
        Имя обязательно. Остальные поля можно заполнить сейчас или позже.
      </p>
    </header>

    <div v-if="error" class="character-form__error" role="alert">
      <p class="character-form__error-title">Не удалось сохранить персонажа</p>
      <p class="character-form__error-message">{{ error }}</p>
    </div>

    <div class="character-form__grid">
      <label class="character-form__field">
        <span class="character-form__label">Имя <span class="character-form__required">*</span></span>
        <input
          v-model="draft.name"
          class="character-form__input"
          :class="{ 'character-form__input--invalid': nameTrimmed.length === 0 && draft.name.length > 0 }"
          type="text"
          name="name"
          autocomplete="off"
          maxlength="120"
          required
          placeholder="Введите имя"
          :disabled="busy"
        />
        <span class="character-form__hint">Как персонажа будут звать в чате.</span>
      </label>

      <label class="character-form__field">
        <span class="character-form__label">Роль / системный промпт</span>
        <textarea
          v-model="draft.system_prompt"
          class="character-form__input character-form__textarea"
          name="system_prompt"
          rows="3"
          placeholder="Например: Библиотекарь из Калининграда, тёплая и внимательная собеседница."
          :disabled="busy"
        />
        <span class="character-form__hint">Короткое описание роли и тона персонажа.</span>
      </label>

      <label class="character-form__field">
        <span class="character-form__label">Биография</span>
        <textarea
          v-model="draft.backstory"
          class="character-form__input character-form__textarea"
          name="backstory"
          rows="4"
          placeholder="История персонажа, важные факты о прошлом."
          :disabled="busy"
        />
      </label>

      <label class="character-form__field">
        <span class="character-form__label">Лор / заметки о мире</span>
        <textarea
          v-model="draft.lore"
          class="character-form__input character-form__textarea"
          name="lore"
          rows="4"
          placeholder="Детали мира, устойчивые факты и правила персонажа."
          :disabled="busy"
        />
      </label>

      <div class="character-form__row">
        <label class="character-form__field">
          <span class="character-form__label">Город</span>
          <input
            v-model="draft.city"
            class="character-form__input"
            type="text"
            name="city"
            autocomplete="off"
            maxlength="120"
            placeholder="Например: Калининград"
            :disabled="busy"
          />
        </label>

        <label class="character-form__field">
          <span class="character-form__label">Страна</span>
          <input
            v-model="draft.country"
            class="character-form__input"
            type="text"
            name="country"
            autocomplete="off"
            maxlength="120"
            placeholder="Например: Россия"
            :disabled="busy"
          />
        </label>
      </div>
    </div>

    <fieldset class="character-form__friends">
      <div class="character-form__friends-head">
        <div>
          <legend class="character-form__label character-form__label--legend">Друзья персонажа</legend>
          <p class="character-form__hint character-form__hint--tight">
            Необязательно. Помогает персонажу помнить своих близких людей.
          </p>
        </div>
        <button
          type="button"
          class="character-form__button character-form__button--ghost"
          :disabled="busy"
          @click="addFriend"
        >
          Добавить друга
        </button>
      </div>

      <p v-if="draft.friends.length === 0" class="character-form__friends-empty">
        Друзья пока не добавлены.
      </p>

      <div v-else class="character-form__friends-list">
        <div
          v-for="(friend, index) in draft.friends"
          :key="friend.id ?? `new-${index}`"
          class="character-form__friend-card"
        >
          <div class="character-form__friend-grid">
            <label class="character-form__field">
              <span class="character-form__label">Имя друга</span>
              <input
                v-model="friend.name"
                class="character-form__input"
                type="text"
                :name="`friend-name-${index}`"
                autocomplete="off"
                maxlength="120"
                placeholder="Имя"
                :disabled="busy"
              />
            </label>

            <label class="character-form__field">
              <span class="character-form__label">Отношения</span>
              <input
                v-model="friend.relationship"
                class="character-form__input"
                type="text"
                :name="`friend-relationship-${index}`"
                autocomplete="off"
                maxlength="120"
                placeholder="Например: сосед"
                :disabled="busy"
              />
            </label>
          </div>

          <label class="character-form__field">
            <span class="character-form__label">Заметка</span>
            <input
              v-model="friend.notes"
              class="character-form__input"
              type="text"
              :name="`friend-notes-${index}`"
              autocomplete="off"
              maxlength="240"
              placeholder="Короткая заметка (необязательно)"
              :disabled="busy"
            />
          </label>

          <div class="character-form__friend-actions">
            <button
              type="button"
              class="character-form__button character-form__button--danger-ghost"
              :disabled="busy"
              @click="removeFriend(index)"
            >
              Удалить друга
            </button>
          </div>
        </div>
      </div>
    </fieldset>

    <p v-if="nameTrimmed.length === 0" class="character-form__validation" role="status" aria-live="polite">
      {{ nameError }}
    </p>

    <div class="character-form__actions">
      <button type="submit" class="character-form__button character-form__button--primary" :disabled="!canSubmit">
        {{ submitLabel }}
      </button>
      <button type="button" class="character-form__button character-form__button--ghost" :disabled="busy" @click="onCancel">
        Отмена
      </button>
    </div>
  </form>
</template>

<style scoped>
.character-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  padding: var(--space-lg);
  padding-bottom: 0;
  background: var(--color-surface);
  color: var(--color-on-surface);
}

/* Inline usage (no dialog) still needs its own frame. */
.character-form--framed {
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-lg);
}

.character-form__header {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.character-form__eyebrow {
  margin: 0;
  font: 500 12px/16px var(--font-sans);
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.character-form__title {
  margin: 0;
  font: 600 22px/30px var(--font-heading);
  color: var(--color-on-surface);
}

.character-form__subtitle {
  margin: 0;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-form__error {
  padding: var(--space-md);
  border: 1px solid var(--color-error);
  border-radius: var(--radius-md);
  background: var(--color-error-container);
  color: var(--color-on-error-container);
}

.character-form__error-title {
  margin: 0;
  font: 600 14px/20px var(--font-sans);
  color: var(--color-error);
}

.character-form__error-message {
  margin: 4px 0 0;
  font: 400 13px/20px var(--font-sans);
}

.character-form__grid {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

/* Wide dialog: pair the short fields so the form does not become a long strip. */
@media (min-width: 760px) {
  .character-form__grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: start;
  }

  .character-form__grid > .character-form__field:has(textarea),
  .character-form__grid > .character-form__row {
    grid-column: 1 / -1;
  }

  .character-form__row {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--space-md);
  }
}

.character-form__row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-md);
}

.character-form__field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.character-form__label {
  font: 500 14px/20px var(--font-sans);
  color: var(--color-on-surface);
}

.character-form__label--legend {
  padding: 0;
}

.character-form__required {
  color: var(--color-error);
}

.character-form__hint {
  margin: 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-form__hint--tight {
  margin-top: 4px;
}

.character-form__input {
  width: 100%;
  min-width: 0;
  padding: 10px 12px;
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-sm);
  background: var(--color-surface-container-lowest);
  color: var(--color-on-surface);
  font: 400 14px/21px var(--font-sans);
  transition:
    border-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    background-color var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.character-form__input::placeholder {
  color: color-mix(in srgb, var(--color-on-surface-variant) 75%, transparent);
}

.character-form__input:hover:not(:disabled) {
  border-color: color-mix(in srgb, var(--color-primary) 40%, var(--color-outline-variant));
}

.character-form__input:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 1px;
  border-color: var(--color-primary);
}

.character-form__input:disabled {
  opacity: 0.72;
  background: var(--color-surface-variant);
}

.character-form__input--invalid {
  border-color: color-mix(in srgb, var(--color-error) 60%, var(--color-outline-variant));
}

.character-form__textarea {
  min-height: 96px;
  resize: vertical;
  line-height: 22px;
}

.character-form__friends {
  margin: 0;
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface-container-low);
  min-width: 0;
}

.character-form__friends-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  margin-bottom: var(--space-md);
}

.character-form__friends-empty {
  margin: 0;
  padding: var(--space-md);
  border: 1px dashed var(--color-outline-variant);
  border-radius: var(--radius-sm);
  background: color-mix(in srgb, var(--color-surface) 70%, transparent);
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-form__friends-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.character-form__friend-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  padding: var(--space-md);
  border: 1px solid var(--color-paper-rule);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
}

.character-form__friend-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-md);
}

.character-form__friend-actions {
  display: flex;
  justify-content: flex-start;
}

.character-form__validation {
  margin: 0;
  font: 400 13px/20px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.character-form__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  /* Keep save/cancel reachable while the long form scrolls. */
  position: sticky;
  bottom: 0;
  z-index: 1;
  margin: var(--space-xs) calc(-1 * var(--space-lg)) 0;
  padding: var(--space-md) var(--space-lg);
  padding-bottom: calc(var(--space-md) + env(safe-area-inset-bottom, 0px));
  border-top: 1px solid var(--color-divider);
  background: var(--color-surface);
}

.character-form__button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 40px;
  padding: 9px 16px;
  border: 1px solid var(--color-outline-variant);
  border-radius: 999px;
  background: transparent;
  color: var(--color-on-surface);
  font: 500 14px/20px var(--font-sans);
  cursor: pointer;
  transition:
    background-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    border-color var(--duration-short4, 200ms) var(--ease-standard, ease),
    color var(--duration-short4, 200ms) var(--ease-standard, ease);
}

.character-form__button:hover:not(:disabled) {
  background: color-mix(in srgb, var(--color-on-surface) 5%, transparent);
}

.character-form__button:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.character-form__button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.character-form__button--primary {
  border-color: var(--color-primary);
  background: var(--color-primary);
  color: var(--color-on-primary);
}

.character-form__button--primary:hover:not(:disabled) {
  background: var(--color-primary-pressed);
  border-color: var(--color-primary-pressed);
}

.character-form__button--ghost {
  background: transparent;
}

.character-form__button--danger-ghost {
  color: var(--color-error);
  border-color: color-mix(in srgb, var(--color-error) 30%, var(--color-outline-variant));
}

.character-form__button--danger-ghost:hover:not(:disabled) {
  background: var(--color-error-container);
}

@media (max-width: 720px) {
  .character-form {
    padding: var(--space-md);
  }

  .character-form__row,
  .character-form__friend-grid {
    grid-template-columns: 1fr;
  }

  .character-form__friends-head {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
