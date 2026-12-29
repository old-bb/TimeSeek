<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import HealthBadge from './HealthBadge.vue'

const route = useRoute()

const isLibrary = computed(() => route.name === 'library' || route.name === 'watch' || route.name === 'handout')
const isAssistant = computed(() => route.name === 'assistant')
const isExperiments = computed(() => route.name === 'experiments')
</script>

<template>
  <header class="topbar">
    <div class="topbar-inner">
      <router-link to="/" class="brand" aria-label="TimeSeek 知识时光机 · 返回视频库">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 40 40" width="34" height="34" fill="none">
            <rect width="40" height="40" rx="9" fill="#1f1c17" />
            <circle cx="20" cy="20" r="11.2" stroke="#f3eee4" stroke-width="1.5" opacity="0.88" />
            <path d="M17.4 14.6v10.8L26 20z" fill="#f3eee4" />
            <circle cx="30.6" cy="9.4" r="3.2" fill="#b5452c" />
          </svg>
        </span>
        <span class="brand-copy">
          <span class="brand-name">TimeSeek</span>
          <span class="brand-sub">知识时光机</span>
        </span>
      </router-link>

      <nav class="topnav" aria-label="主导航">
        <router-link
          to="/"
          class="nav-link"
          :class="{ 'is-active': isLibrary }"
          :aria-current="isLibrary ? 'page' : undefined"
        >
          视频库
        </router-link>
        <router-link
          to="/assistant"
          class="nav-link"
          :class="{ 'is-active': isAssistant }"
          :aria-current="isAssistant ? 'page' : undefined"
        >
          AI 助教
        </router-link>
        <router-link
          to="/experiments"
          class="nav-link"
          :class="{ 'is-active': isExperiments }"
          :aria-current="isExperiments ? 'page' : undefined"
        >
          实验报告
        </router-link>
      </nav>

      <div class="topbar-right">
        <HealthBadge />
      </div>
    </div>
  </header>
</template>

<style scoped>
.topbar {
  position: sticky;
  top: 0;
  z-index: 60;
  background: rgba(243, 238, 228, 0.9);
  border-bottom: 1px solid var(--border);
  backdrop-filter: saturate(1.15) blur(12px);
  -webkit-backdrop-filter: saturate(1.15) blur(12px);
}

.topbar-inner {
  display: flex;
  align-items: center;
  gap: 40px;
  width: 100%;
  max-width: 1360px;
  height: var(--topbar-h);
  margin: 0 auto;
  padding: 0 32px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 11px;
  flex: none;
  color: var(--ink);
  text-decoration: none;
}

.brand-mark {
  display: inline-flex;
  transition: transform 0.25s ease;
}

.brand:hover .brand-mark {
  transform: rotate(-3deg);
}

.brand-copy {
  display: inline-flex;
  align-items: baseline;
  gap: 9px;
  white-space: nowrap;
}

.brand-name {
  font-family: var(--font-display);
  font-size: 23px;
  font-weight: 900;
  letter-spacing: -0.02em;
  line-height: 1;
  color: var(--ink);
}

.brand-sub {
  font-size: 12px;
  font-weight: 500;
  color: var(--muted);
  letter-spacing: 0.1em;
}

.topnav {
  display: flex;
  align-items: stretch;
  align-self: stretch;
  gap: 26px;
}

.nav-link {
  display: inline-flex;
  align-items: center;
  height: 100%;
  padding: 0 1px;
  color: var(--muted);
  font-size: 13.5px;
  font-weight: 600;
  letter-spacing: 0.01em;
  text-decoration: none;
  white-space: nowrap;
  box-shadow: inset 0 -2px 0 transparent;
  transition: color 0.18s ease, box-shadow 0.18s ease;
}

.nav-link:hover {
  color: var(--ink);
}

.nav-link.is-active {
  color: var(--ink);
  box-shadow: inset 0 -2px 0 var(--primary);
}

.topbar-right {
  margin-left: auto;
  display: flex;
  align-items: center;
}

@media (max-width: 760px) {
  .topbar-inner {
    height: auto;
    min-height: var(--topbar-h);
    flex-wrap: wrap;
    gap: 0 14px;
    padding: 10px 16px 0;
  }
  .topnav {
    order: 3;
    width: 100%;
    gap: 22px;
    height: 40px;
    margin-top: 2px;
    border-top: 1px solid var(--border);
  }
  .nav-link {
    height: 40px;
  }
  .topbar-right {
    margin-left: auto;
  }
  .brand-sub {
    display: none;
  }
}
</style>
