<script setup lang="ts">
import AppHeader from './components/AppHeader.vue'
</script>

<template>
  <div class="app-shell">
    <a class="skip-link" href="#main-content">跳到主要内容</a>
    <AppHeader />
    <main id="main-content" class="app-main" tabindex="-1">
      <router-view v-slot="{ Component }">
        <component :is="Component" :key="$route.path" />
      </router-view>
    </main>
    <footer class="app-footer">
      <div class="app-footer-inner">
        <span class="footer-brand">TimeSeek 知识时光机</span>
        <span class="footer-tag">本地离线检索 · 证据可回看</span>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.app-main {
  flex: 1;
  outline: none;
}

.skip-link {
  position: fixed;
  top: -60px;
  left: 16px;
  z-index: 100;
  padding: 8px 14px;
  border-radius: 9px;
  background: var(--ink);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  transition: top 0.15s ease;
}

.skip-link:focus {
  top: 10px;
}

.app-footer {
  padding: 22px 32px 30px;
  border-top: 1px solid var(--border);
  color: var(--muted-2);
  font-size: 12px;
}

.app-footer-inner {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 6px 16px;
  max-width: 1296px;
  margin: 0 auto;
}

.footer-brand {
  font-family: var(--font-display);
  color: var(--ink-2);
  font-size: 14px;
  font-weight: 900;
}

.footer-tag {
  color: var(--muted-2);
  font-size: 11.5px;
  letter-spacing: 0.04em;
}
</style>
