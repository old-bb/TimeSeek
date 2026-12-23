<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import HealthBadge from './HealthBadge.vue'
import Icon from './Icon.vue'

const route = useRoute()

const isLibrary = computed(() => route.name === 'library' || route.name === 'watch')
const isExperiments = computed(() => route.name === 'experiments')
</script>

<template>
  <header class="topbar">
    <div class="topbar-inner">
      <router-link to="/" class="brand" aria-label="TimeSeek 知识时光机 · 返回视频库">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 40 40" width="34" height="34" fill="none">
            <defs>
              <linearGradient id="ts-brand-gradient" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stop-color="#6366f1" />
                <stop offset="1" stop-color="#4338ca" />
              </linearGradient>
            </defs>
            <rect width="40" height="40" rx="11" fill="url(#ts-brand-gradient)" />
            <circle cx="20" cy="20" r="10.5" stroke="#fff" stroke-width="2" opacity="0.92" />
            <path d="M17.2 15.2v9.6L25.2 20z" fill="#fff" />
            <path
              d="M20 6.2v2.6M20 31.2v2.6M6.2 20h2.6M31.2 20h2.6"
              stroke="#fbbf24"
              stroke-width="2"
              stroke-linecap="round"
            />
          </svg>
        </span>
        <span class="brand-copy">
          <span class="brand-name">TimeSeek</span>
          <span class="brand-divider" aria-hidden="true"></span>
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
          <Icon name="film" :size="16" />
          <span>视频库</span>
        </router-link>
        <router-link
          to="/experiments"
          class="nav-link"
          :class="{ 'is-active': isExperiments }"
          :aria-current="isExperiments ? 'page' : undefined"
        >
          <Icon name="chart" :size="16" />
          <span>实验报告</span>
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
  background: rgba(255, 255, 255, 0.86);
  border-bottom: 1px solid rgba(226, 229, 238, 0.92);
  backdrop-filter: saturate(1.5) blur(14px);
  -webkit-backdrop-filter: saturate(1.5) blur(14px);
}

.topbar-inner {
  display: flex;
  align-items: center;
  gap: 22px;
  width: 100%;
  max-width: 1400px;
  height: var(--topbar-h);
  margin: 0 auto;
  padding: 0 24px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  flex: none;
  color: var(--ink);
  text-decoration: none;
  border-radius: 10px;
}

.brand-mark {
  display: inline-flex;
  transition: transform 0.2s ease;
}

.brand:hover .brand-mark {
  transform: rotate(-4deg) scale(1.03);
}

.brand-copy {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  white-space: nowrap;
}

.brand-name {
  font-size: 18.5px;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: var(--ink);
}

.brand-divider {
  width: 1px;
  height: 14px;
  background: var(--border-strong);
}

.brand-sub {
  font-size: 13px;
  font-weight: 600;
  color: var(--muted);
  letter-spacing: 0.02em;
}

.topnav {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: 4px;
}

.nav-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 12px;
  border-radius: 10px;
  color: var(--muted);
  font-size: 13.5px;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  transition: color 0.18s ease, background-color 0.18s ease;
}

.nav-link:hover {
  color: var(--ink);
  background: var(--surface-3);
}

.nav-link.is-active {
  color: var(--primary-strong);
  background: var(--primary-soft);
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
    gap: 8px 12px;
    padding: 9px 16px;
  }
  .brand-copy {
    gap: 6px;
  }
  .brand-sub {
    font-size: 12px;
  }
  .topbar-right {
    margin-left: auto;
  }
  .topnav {
    order: 3;
    width: 100%;
    margin-left: 0;
    gap: 6px;
    border-top: 1px solid var(--border);
    padding-top: 8px;
  }
  .nav-link {
    flex: 1;
    justify-content: center;
    height: 34px;
  }
}

@media (max-width: 400px) {
  .brand-sub,
  .brand-divider {
    display: none;
  }
}
</style>
