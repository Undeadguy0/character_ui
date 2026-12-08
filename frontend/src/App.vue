<script setup lang="ts">
import ChatView from '@/components/chat/ChatView.vue'
</script>

<template>
  <div class="app-shell">
    <header class="app-shell__top">
      <div class="app-shell__brand">
        <span class="app-shell__logo" aria-hidden="true">
          <svg
            viewBox="0 0 24 24"
            width="22"
            height="22"
            fill="none"
            stroke="currentColor"
            stroke-width="1.5"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M9 3h6" />
            <path d="M10 3v2h4V3" />
            <path d="M7 7h10v9a5 5 0 0 1-5 5 5 5 0 0 1-5-5z" />
            <path d="M9.5 11.5c1.5-1.6 3.5-1.6 5 0" />
            <path d="M12 15v2" />
          </svg>
        </span>
        <div>
          <div class="app-shell__wordmark">Фонарь</div>
          <div class="app-shell__tagline">разговор, в котором есть город</div>
        </div>
      </div>
    </header>

    <main class="app-shell__main">
      <ChatView />
    </main>
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  height: 100vh;
  background: var(--color-background);
  color: var(--color-on-background);
}

.app-shell__top {
  flex: none;
  display: flex;
  align-items: center;
  min-height: 62px;
  padding: 0 var(--space-xxl);
  border-bottom: 1px solid var(--color-divider);
  background: var(--color-surface);
}

.app-shell__brand {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.app-shell__logo {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: var(--radius-md);
  background: var(--color-primary-container);
  color: var(--color-on-primary-container);
}

.app-shell__wordmark {
  font: 600 18px/24px var(--font-heading);
  color: var(--color-on-surface);
}

.app-shell__tagline {
  font: 400 12px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.app-shell__main {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  max-width: 720px;
  width: 100%;
  margin: 0 auto;
  border-inline: 1px solid var(--color-divider);
  background: var(--color-surface);
}
</style>
