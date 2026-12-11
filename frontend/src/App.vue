<script setup lang="ts">
import { computed, ref } from 'vue'

import ChatView from '@/components/chat/ChatView.vue'
import AppTabs from '@/components/common/AppTabs.vue'

interface AppTabItem {
  id: string
  label: string
  disabled?: boolean
}

const mobileTab = ref('chat')
const panelTab = ref('memory')

const mobileTabs: AppTabItem[] = [
  { id: 'chat', label: 'Чат' },
  { id: 'character', label: 'Персонаж' },
  { id: 'memory', label: 'Память' },
  { id: 'news', label: 'Новости' },
  { id: 'style', label: 'Стиль' },
  { id: 'settings', label: 'Настройки' },
]

const panelTabs: AppTabItem[] = [
  { id: 'memory', label: 'Память' },
  { id: 'news', label: 'Новости' },
  { id: 'style', label: 'Стиль' },
  { id: 'settings', label: 'Настройки' },
]

const panelTabIds = new Set(panelTabs.map((tab) => tab.id))

const showChatOnMobile = computed(() => mobileTab.value === 'chat')
const showCharacterOnMobile = computed(() => mobileTab.value === 'character')
const showPanelsOnMobile = computed(() => panelTabIds.has(mobileTab.value))

const activePanelTab = computed({
  get: () => (panelTabIds.has(mobileTab.value) ? mobileTab.value : panelTab.value),
  set: (value: string) => {
    panelTab.value = value
    if (mobileTab.value !== 'chat' && mobileTab.value !== 'character') {
      mobileTab.value = value
    }
  },
})

function selectMobileTab(id: string): void {
  mobileTab.value = id
  if (panelTabIds.has(id)) {
    panelTab.value = id
  }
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
        <span class="app-header__meta-label">Живой собеседник</span>
      </div>
    </header>

    <div class="mobile-nav" aria-label="Навигация по разделам">
      <AppTabs
        :tabs="mobileTabs"
        :model-value="mobileTab"
        aria-label="Разделы приложения"
        @update:model-value="selectMobileTab"
      >
        <template v-for="tab in mobileTabs" :key="tab.id" #[tab.id]>
          <span class="mobile-nav__panel-anchor" />
        </template>
      </AppTabs>
    </div>

    <main class="app-main">
      <section
        class="chat-area"
        :class="{ 'chat-area--mobile-hidden': !showChatOnMobile }"
        aria-label="Чат"
      >
        <div class="chat-area__surface">
          <ChatView />
        </div>
      </section>

      <aside
        class="side-area"
        :class="{ 'side-area--mobile-hidden': showChatOnMobile }"
        aria-label="Панель персонажа и разделы"
      >
        <section
          class="character-panel-slot"
          :class="{ 'character-panel-slot--mobile-hidden': !showCharacterOnMobile && !(!showChatOnMobile && !showPanelsOnMobile) }"
          aria-label="Персонаж"
        >
          <slot name="character-panel">
            <div class="panel-placeholder">
              <p class="panel-placeholder__eyebrow">Персонаж</p>
              <h2 class="panel-placeholder__title">Мира</h2>
              <p class="panel-placeholder__text">
                Здесь появится портрет, настроение и эмоциональный фон.
              </p>
              <div class="panel-placeholder__summary" aria-hidden="true">
                <div class="panel-placeholder__avatar">М</div>
                <div class="panel-placeholder__meta">
                  <p class="panel-placeholder__name">Спокойная радость</p>
                  <p class="panel-placeholder__note">панель персонажа подключится на следующем шаге</p>
                </div>
              </div>
            </div>
          </slot>
        </section>

        <section
          class="tabs-area"
          :class="{ 'tabs-area--mobile-hidden': !showPanelsOnMobile }"
          aria-label="Разделы"
        >
          <AppTabs
            :tabs="panelTabs"
            :model-value="activePanelTab"
            aria-label="Память, новости, стиль и настройки"
            @update:model-value="activePanelTab = $event"
          >
            <template #memory>
              <slot name="memory-tab">
                <div class="panel-placeholder panel-placeholder--tab">
                  <p class="panel-placeholder__eyebrow">Память</p>
                  <h2 class="panel-placeholder__title">Факты о вас</h2>
                  <p class="panel-placeholder__text">
                    Список сохранённых фактов и управление ими появятся в этом разделе.
                  </p>
                </div>
              </slot>
            </template>

            <template #news>
              <slot name="news-tab">
                <div class="panel-placeholder panel-placeholder--tab">
                  <p class="panel-placeholder__eyebrow">Новости</p>
                  <h2 class="panel-placeholder__title">Лента города</h2>
                  <p class="panel-placeholder__text">
                    Реальные новости и ссылки на источники появятся в этом разделе.
                  </p>
                </div>
              </slot>
            </template>

            <template #style>
              <slot name="style-tab">
                <div class="panel-placeholder panel-placeholder--tab">
                  <p class="panel-placeholder__eyebrow">Стиль</p>
                  <h2 class="panel-placeholder__title">Как Мира отвечает</h2>
                  <p class="panel-placeholder__text">
                    Параметры стиля, история изменений и сброс появятся в этом разделе.
                  </p>
                </div>
              </slot>
            </template>

            <template #settings>
              <slot name="settings-tab">
                <div class="panel-placeholder panel-placeholder--tab">
                  <p class="panel-placeholder__eyebrow">Настройки</p>
                  <h2 class="panel-placeholder__title">Провайдеры и источники</h2>
                  <p class="panel-placeholder__text">
                    Настройки LLM, RSS-источников и оценщика появятся в этом разделе.
                  </p>
                </div>
              </slot>
            </template>
          </AppTabs>
        </section>
      </aside>
    </main>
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

.mobile-nav {
  display: none;
  flex: none;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-divider);
}

.mobile-nav__panel-anchor {
  display: none;
}

.app-main {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1.55fr) minmax(320px, 0.95fr);
  gap: 0;
  width: min(100%, 1680px);
  margin: 0 auto;
  overflow: hidden;
}

.chat-area {
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: var(--space-lg);
  padding-right: calc(var(--space-lg) / 2);
}

.chat-area__surface {
  min-width: 0;
  min-height: 0;
  height: 100%;
  flex: 1;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: 0 1px 2px rgba(36, 31, 24, 0.04);
}

.side-area {
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  padding: var(--space-lg);
  padding-left: calc(var(--space-lg) / 2);
  overflow: auto;
}

.character-panel-slot,
.tabs-area {
  min-width: 0;
  background: var(--color-surface);
  border: 1px solid var(--color-outline-variant);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: 0 1px 2px rgba(36, 31, 24, 0.04);
}

.character-panel-slot {
  flex: none;
}

.tabs-area {
  flex: 1;
  min-height: 280px;
  display: flex;
  flex-direction: column;
}

.tabs-area :deep(.app-tabs) {
  flex: 1;
  min-height: 0;
}

.tabs-area :deep(.app-tabs__panels) {
  overflow: auto;
}

.panel-placeholder {
  padding: var(--space-xl);
}

.panel-placeholder--tab {
  min-height: 220px;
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

  .mobile-nav {
    display: block;
  }

  .mobile-nav :deep(.app-tabs__panels) {
    display: none;
  }

  .mobile-nav :deep(.app-tabs__list) {
    padding: 0 var(--space-sm);
  }

  .app-main {
    display: flex;
    flex-direction: column;
    width: 100%;
    min-height: 0;
    overflow: hidden;
  }

  .chat-area,
  .side-area {
    padding: var(--space-md);
  }

  .chat-area {
    flex: 1;
    min-height: 0;
    display: flex;
    padding-bottom: calc(var(--space-sm) + env(safe-area-inset-bottom, 0px));
  }

  .chat-area__surface {
    flex: 1;
    min-height: 0;
    height: auto;
  }

  .side-area {
    flex: 1;
    min-height: 0;
    gap: var(--space-md);
    overflow: auto;
    padding-bottom: calc(var(--space-md) + env(safe-area-inset-bottom, 0px));
  }

  .chat-area--mobile-hidden,
  .side-area--mobile-hidden,
  .character-panel-slot--mobile-hidden,
  .tabs-area--mobile-hidden {
    display: none !important;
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

  .chat-area,
  .side-area {
    padding: var(--space-sm);
  }

  .chat-area {
    padding-bottom: calc(var(--space-xs) + env(safe-area-inset-bottom, 0px));
  }

  .chat-area__surface,
  .character-panel-slot,
  .tabs-area {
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

  .chat-area,
  .side-area {
    padding: 6px;
  }

  .chat-area {
    padding-bottom: calc(4px + env(safe-area-inset-bottom, 0px));
  }

  .chat-area__surface,
  .character-panel-slot,
  .tabs-area {
    border-radius: var(--radius-sm);
  }
}
</style>
