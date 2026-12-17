<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import ChatView from '@/components/chat/ChatView.vue'
import CharacterPanel from '@/components/character/CharacterPanel.vue'
import EmotionJournal from '@/components/character/EmotionJournal.vue'
import AppNav from '@/components/common/AppNav.vue'
import MemoryTab from '@/components/tabs/MemoryTab.vue'
import NewsTab from '@/components/tabs/NewsTab.vue'
import StyleTab from '@/components/tabs/StyleTab.vue'
import SettingsTab from '@/components/tabs/SettingsTab.vue'
import CharacterList from '@/components/characters/CharacterList.vue'
import CharacterFormDialog from '@/components/characters/CharacterFormDialog.vue'
import LoreSuggestionsPanel from '@/components/characters/LoreSuggestionsPanel.vue'
import { createCharacter, deleteCharacter, updateCharacter } from '@/api/characters'
import { getSafeErrorMessage } from '@/api/client'
import { useCharactersStore } from '@/stores/characters'
import { useChatStore } from '@/stores/chat'
import { useMoodStore } from '@/stores/mood'
import type { Character, CharacterCreateRequest, CharacterUpdateRequest } from '@/types/character'

type CharacterFormMode = 'create' | 'edit'

/** All sections are full-width pages reached from the top navigation. */
const activeTab = ref('characters')

const charactersStore = useCharactersStore()
const chatStore = useChatStore()
const moodStore = useMoodStore()

const characterFormMode = ref<CharacterFormMode | null>(null)
const editingCharacter = ref<Character | null>(null)
const formBusy = ref(false)
const formError = ref<string | null>(null)
const actionError = ref<string | null>(null)

const selectedCharacterId = computed(() => charactersStore.selectedCharacterId)
const hasSelectedCharacter = computed(() => !!selectedCharacterId.value)

onMounted(async () => {
  await charactersStore.loadCharacters()
  // No hidden default character: if none exist, stay on the characters page.
  activeTab.value = charactersStore.selectedCharacterId ? 'chat' : 'characters'
})

watch(
  selectedCharacterId,
  (characterId) => {
    moodStore.setCharacterId(characterId)
    if (characterId) {
      void moodStore.refresh().catch(() => {
        // Store exposes the error state; the shell keeps chat usable.
      })
    }
  },
  { immediate: true },
)

const appTabs = computed<{ id: string; label: string }[]>(() => [
  { id: 'chat', label: 'Чат' },
  { id: 'character', label: 'Персонаж' },
  { id: 'characters', label: 'Персонажи' },
  { id: 'lore', label: 'Лор' },
  { id: 'memory', label: 'Память' },
  { id: 'news', label: 'Новости' },
  { id: 'style', label: 'Стиль' },
  { id: 'settings', label: 'Настройки' },
])

const activeCharacter = computed(() => charactersStore.selectedCharacter)

function selectTab(id: string): void {
  activeTab.value = id
}

function openCreateCharacter(): void {
  formError.value = null
  actionError.value = null
  editingCharacter.value = null
  characterFormMode.value = 'create'
}

function openEditCharacter(character: Character): void {
  formError.value = null
  actionError.value = null
  editingCharacter.value = character
  characterFormMode.value = 'edit'
}

function closeCharacterForm(): void {
  characterFormMode.value = null
  editingCharacter.value = null
  formError.value = null
}

function selectCharacter(characterId: string): void {
  actionError.value = null
  charactersStore.selectCharacter(characterId)
  // ChatPanel loads conversations for the selected character.
  activeTab.value = 'chat'
}

async function handleCharacterSubmit(payload: CharacterCreateRequest | CharacterUpdateRequest): Promise<void> {
  formBusy.value = true
  formError.value = null
  actionError.value = null
  try {
    if (characterFormMode.value === 'edit' && editingCharacter.value) {
      const response = await updateCharacter(editingCharacter.value.id, payload as CharacterUpdateRequest)
      await charactersStore.loadCharacters()
      charactersStore.selectCharacter(response.character.id)
      closeCharacterForm()
      return
    }

    const response = await createCharacter(payload as CharacterCreateRequest)
    await charactersStore.loadCharacters()
    charactersStore.selectCharacter(response.character.id)
    closeCharacterForm()
    activeTab.value = 'chat'
  } catch (err) {
    formError.value = getSafeErrorMessage(err)
  } finally {
    formBusy.value = false
  }
}

async function handleDeleteCharacter(characterId: string): Promise<void> {
  const character = charactersStore.characters.find((item) => item.id === characterId)
  const name = character?.name?.trim() || 'этого персонажа'
  const confirmed = window.confirm(
    `Удалить персонажа «${name}»? Все связанные чаты и данные будут удалены.`,
  )
  if (!confirmed) return

  actionError.value = null
  try {
    const deletingSelected = selectedCharacterId.value === characterId
    await deleteCharacter(characterId)
    if (deletingSelected) {
      charactersStore.selectCharacter(null)
      chatStore.reset()
      moodStore.setCharacterId(null)
    }
    await charactersStore.loadCharacters()
    if (!charactersStore.hasCharacters) {
      activeTab.value = 'characters'
    }
  } catch (err) {
    actionError.value = getSafeErrorMessage(err)
  }
}

async function retryLoadCharacters(): Promise<void> {
  actionError.value = null
  await charactersStore.loadCharacters()
}
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="app-header__brand">
        <span class="app-header__mark" aria-hidden="true">
          <svg
            viewBox="0 0 24 24"
            width="20"
            height="20"
            fill="none"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M6 4.5h8.5a2.5 2.5 0 0 1 2.5 2.5v11l-3-2H6a2 2 0 0 1-2-2v-7.5A2 2 0 0 1 6 4.5Z" />
            <path d="M8 8.5h5" />
            <path d="M8 12h3.5" />
          </svg>
        </span>
        <div class="app-header__brand-text">
          <p class="app-header__wordmark">Дневник</p>
          <p class="app-header__tagline">разговор, который помнит</p>
        </div>
      </div>

      <div class="app-header__meta">
        <span class="app-header__meta-label">
          {{ activeCharacter ? `Персонаж: ${activeCharacter.name}` : 'Живой собеседник' }}
        </span>
      </div>
    </header>

    <AppNav
      :items="appTabs"
      :model-value="activeTab"
      @update:model-value="selectTab"
    />

    <main class="app-main">
      <div class="app-main__content">
        <template v-if="activeTab === 'chat'">
          <section class="page page--chat" aria-label="Чат">
            <ChatView v-if="hasSelectedCharacter" />
            <div v-else class="panel-placeholder panel-placeholder--page" role="status">
              <p class="panel-placeholder__eyebrow">Чат</p>
              <h2 class="panel-placeholder__title">Выберите персонажа</h2>
              <p class="panel-placeholder__text">
                Создайте персонажа или выберите его на странице «Персонажи», чтобы начать новый чат.
              </p>
              <button
                type="button"
                class="app-action app-action--primary"
                @click="selectTab('characters')"
              >
                Перейти к персонажам
              </button>
            </div>
          </section>
        </template>

        <template v-if="activeTab === 'character'">
          <section class="page page--character" aria-label="Персонаж">
            <CharacterPanel v-if="hasSelectedCharacter">
              <template #journal>
                <EmotionJournal
                  :entries="moodStore.journal"
                  :loading="moodStore.isLoading && moodStore.journal.length === 0"
                  :error="moodStore.journal.length === 0 ? moodStore.error : null"
                />
              </template>
            </CharacterPanel>
            <div v-else class="panel-placeholder panel-placeholder--page" role="status">
              <p class="panel-placeholder__eyebrow">Персонаж</p>
              <h2 class="panel-placeholder__title">Сначала выберите персонажа</h2>
              <p class="panel-placeholder__text">
                Профиль, настроение и дневник настроения доступны для выбранного персонажа.
              </p>
              <button
                type="button"
                class="app-action app-action--primary"
                @click="selectTab('characters')"
              >
                Перейти к персонажам
              </button>
            </div>
          </section>
        </template>

        <template v-if="activeTab === 'characters'">
          <section class="page page--characters" aria-label="Персонажи">
            <p v-if="actionError" class="page__error" role="alert">{{ actionError }}</p>
            <CharacterList
              :characters="charactersStore.characters"
              :selected-character-id="selectedCharacterId"
              :loading="charactersStore.isLoadingCharacters"
              :error="charactersStore.error"
              @select="selectCharacter"
              @create="openCreateCharacter"
              @edit="openEditCharacter"
              @delete="handleDeleteCharacter"
              @retry="retryLoadCharacters"
            />
          </section>
        </template>

        <template v-if="activeTab === 'lore'">
          <section class="page" aria-label="Лор">
            <div v-if="!hasSelectedCharacter" class="panel-placeholder panel-placeholder--page">
              <p class="panel-placeholder__eyebrow">Лор</p>
              <h2 class="panel-placeholder__title">Сначала выберите персонажа</h2>
              <p class="panel-placeholder__text">
                Предложения по лору доступны в контексте выбранного персонажа.
              </p>
              <button type="button" class="app-action app-action--primary" @click="selectTab('characters')">
                Перейти к персонажам
              </button>
            </div>
            <LoreSuggestionsPanel v-else />
          </section>
        </template>

        <template v-if="activeTab === 'memory'">
          <section class="page" aria-label="Память">
            <div v-if="!hasSelectedCharacter" class="panel-placeholder panel-placeholder--page">
              <p class="panel-placeholder__eyebrow">Память</p>
              <h2 class="panel-placeholder__title">Сначала выберите персонажа</h2>
              <p class="panel-placeholder__text">
                Память хранится отдельно для каждого персонажа.
              </p>
              <button type="button" class="app-action app-action--primary" @click="selectTab('characters')">
                Перейти к персонажам
              </button>
            </div>
            <MemoryTab v-else />
          </section>
        </template>

        <template v-if="activeTab === 'news'">
          <section class="page" aria-label="Новости">
            <div v-if="!hasSelectedCharacter" class="panel-placeholder panel-placeholder--page">
              <p class="panel-placeholder__eyebrow">Новости</p>
              <h2 class="panel-placeholder__title">Сначала выберите персонажа</h2>
              <p class="panel-placeholder__text">
                Новости и источники настраиваются для выбранного персонажа.
              </p>
              <button type="button" class="app-action app-action--primary" @click="selectTab('characters')">
                Перейти к персонажам
              </button>
            </div>
            <NewsTab v-else />
          </section>
        </template>

        <template v-if="activeTab === 'style'">
          <section class="page" aria-label="Стиль">
            <div v-if="!hasSelectedCharacter" class="panel-placeholder panel-placeholder--page">
              <p class="panel-placeholder__eyebrow">Стиль</p>
              <h2 class="panel-placeholder__title">Сначала выберите персонажа</h2>
              <p class="panel-placeholder__text">
                Стиль общения настраивается отдельно для каждого персонажа.
              </p>
              <button type="button" class="app-action app-action--primary" @click="selectTab('characters')">
                Перейти к персонажам
              </button>
            </div>
            <StyleTab v-else />
          </section>
        </template>

        <template v-if="activeTab === 'settings'">
          <section class="page" aria-label="Настройки">
            <div v-if="!hasSelectedCharacter" class="panel-placeholder panel-placeholder--page">
              <p class="panel-placeholder__eyebrow">Настройки</p>
              <h2 class="panel-placeholder__title">Сначала выберите персонажа</h2>
              <p class="panel-placeholder__text">
                Настройки источников новостей применяются к выбранному персонажу.
              </p>
              <button type="button" class="app-action app-action--primary" @click="selectTab('characters')">
                Перейти к персонажам
              </button>
            </div>
            <SettingsTab v-else />
          </section>
        </template>
      </div>
    </main>

    <CharacterFormDialog
      v-if="characterFormMode"
      :mode="characterFormMode"
      :initial-character="editingCharacter"
      :busy="formBusy"
      :error="formError"
      @submit="handleCharacterSubmit"
      @close="closeCharacterForm"
    />
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  min-height: 100dvh;
  height: 100dvh;
  display: flex;
  flex-direction: column;
  background: var(--color-background);
  color: var(--color-on-background);
  overflow: hidden;
}

.app-header {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-lg);
  min-height: 72px;
  padding: 12px var(--space-xxl);
  border-bottom: 1px solid var(--color-divider);
  background: var(--color-surface);
}

.app-header__brand {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  min-width: 0;
}

.app-header__mark {
  display: inline-grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border-radius: var(--radius-md);
  background: var(--color-primary-container);
  color: var(--color-on-primary-container);
  border: 1px solid color-mix(in srgb, var(--color-primary) 16%, transparent);
  flex: none;
}

.app-header__brand-text {
  min-width: 0;
}

.app-header__wordmark {
  margin: 0;
  font: 600 24px/30px var(--font-heading);
  color: var(--color-on-surface);
  letter-spacing: -0.2px;
}

.app-header__tagline {
  margin: 2px 0 0;
  font: 400 12px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.app-header__meta-label {
  display: inline-flex;
  align-items: center;
  min-height: 32px;
  padding: 0 12px;
  border-radius: var(--radius-full);
  border: 1px solid var(--color-outline-variant);
  background: var(--color-surface2);
  color: var(--color-on-surface-variant);
  font: 500 11px/16px var(--font-sans);
  letter-spacing: 0.2px;
  white-space: nowrap;
}

.app-main {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  width: min(100%, 1680px);
  margin: 0 auto;
  overflow: hidden;
}

.app-main__content {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: auto;
}

/* Full-width page for whichever section the top navigation selects. */
.page {
  flex: 1;
  min-width: 0;
  min-height: 0;
  padding: var(--space-lg);
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
}

.page--chat {
  padding: var(--space-lg);
}

/* Chat keeps its own framed surface, everything else reads as a page. */
.page--chat > .chat-view,
.page--chat > div {
  min-height: 0;
}

.page--character :deep(.character-panel) {
  width: 100%;
  max-width: 980px;
  /* Center the card in the full-width page. */
  margin-inline: auto;
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-lg);
  background: var(--color-surface);
  box-shadow: 0 1px 2px rgba(36, 31, 24, 0.04);
}

.page--characters :deep(.character-list) {
  max-width: 980px;
}

.page__error {
  margin: 0;
  padding: var(--space-sm) var(--space-md);
  border: 1px solid var(--color-error);
  border-radius: var(--radius-sm);
  background: var(--color-error-container);
  color: var(--color-on-error-container);
  font: 400 13px/20px var(--font-sans);
}

.panel-placeholder {
  padding: var(--space-xl);
}

.panel-placeholder__eyebrow {
  margin: 0 0 var(--space-xs);
  font: 600 10px/14px var(--font-sans);
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: var(--color-on-surface-variant);
}

.panel-placeholder__title {
  margin: 0;
  font: 600 24px/32px var(--font-heading);
  color: var(--color-on-surface);
}

.panel-placeholder__text {
  margin: var(--space-sm) 0 0;
  max-width: 34rem;
  font: 400 14px/21px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.panel-placeholder__summary {
  margin-top: var(--space-lg);
  display: flex;
  align-items: center;
  gap: var(--space-md);
  padding: var(--space-md);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-md);
  background: var(--color-surface2);
}

.panel-placeholder__avatar {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-full);
  display: grid;
  place-items: center;
  background: var(--color-fiction-container);
  color: var(--color-fiction);
  border: 1px solid var(--color-fiction-line);
  font: 600 20px/24px var(--font-heading);
  flex: none;
}

.panel-placeholder__name {
  margin: 0;
  font: 600 16px/24px var(--font-heading);
  color: var(--color-on-surface);
}

.panel-placeholder__note {
  margin: 2px 0 0;
  font: 400 12px/18px var(--font-sans);
  color: var(--color-on-surface-variant);
}

@media (max-width: 1180px) {
  .app-main {
    grid-template-columns: minmax(0, 1.35fr) minmax(300px, 0.9fr);
  }
}

@media (max-width: 980px) {
  .app-header {
    min-height: 64px;
    padding: 10px var(--space-lg);
  }

  .app-header__wordmark {
    font-size: 22px;
    line-height: 28px;
  }

  .app-header__meta {
    display: none;
  }

  .app-main {
    width: 100%;
  }

  .page {
    padding: var(--space-md);
    padding-bottom: calc(var(--space-md) + env(safe-area-inset-bottom, 0px));
    gap: var(--space-md);
  }

  .page--character :deep(.character-panel),
  .page--characters :deep(.character-list) {
    max-width: none;
  }
}

@media (max-width: 640px) {
  .app-header {
    min-height: 56px;
    padding: 8px var(--space-md);
    gap: var(--space-sm);
  }

  .app-header__mark {
    width: 36px;
    height: 36px;
  }

  .app-header__tagline {
    display: none;
  }

  .page {
    padding: var(--space-sm);
    padding-bottom: calc(var(--space-sm) + env(safe-area-inset-bottom, 0px));
  }

  .page--character :deep(.character-panel) {
    border-radius: var(--radius-md);
  }

  .panel-placeholder {
    padding: var(--space-lg);
  }
}

@media (max-width: 420px) {
  .app-header__wordmark {
    font-size: 20px;
    line-height: 26px;
  }

  .page {
    padding: 6px;
    padding-bottom: calc(6px + env(safe-area-inset-bottom, 0px));
  }

  .page--character :deep(.character-panel) {
    border-radius: var(--radius-sm);
  }
}

.panel-placeholder--page {
  margin: auto;
  max-width: 34rem;
}

.app-action {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-top: var(--space-lg);
  min-height: 40px;
  padding: 9px 16px;
  border: 1px solid var(--color-outline-variant);
  border-radius: 999px;
  background: transparent;
  color: var(--color-on-surface);
  font: 500 14px/20px var(--font-sans);
  cursor: pointer;
}

.app-action:hover {
  background: color-mix(in srgb, var(--color-on-surface) 5%, transparent);
}

.app-action:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.app-action--primary {
  border-color: var(--color-primary);
  background: var(--color-primary);
  color: var(--color-on-primary);
}

.app-action--primary:hover {
  background: var(--color-primary-pressed);
  border-color: var(--color-primary-pressed);
}

</style>
