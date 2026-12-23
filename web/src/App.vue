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
        <span class="footer-sep" aria-hidden="true">·</span>
        <span>只呈现可回看的证据，不生成无出处的答案</span>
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
  padding: 18px 24px 26px;
  color: var(--muted-2);
  font-size: 12px;
}

.app-footer-inner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 6px 9px;
  max-width: 1400px;
  margin: 0 auto;
  text-align: center;
}

.footer-brand {
  color: var(--muted);
  font-weight: 600;
}

.footer-sep {
  opacity: 0.6;
}
</style>
