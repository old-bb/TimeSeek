<script setup lang="ts">
import Icon from '../components/Icon.vue'
</script>

<template>
  <div class="page-shell notfound-page">
    <section class="notfound card">
      <p class="notfound-code mono">404</p>
      <p class="eyebrow">页面不存在</p>
      <h1>这条时间线里没有这一页</h1>
      <p class="notfound-lead">你访问的地址不存在，或者链接已经失效。可以回到视频库，或查看实验报告。</p>
      <div class="notfound-actions">
        <router-link to="/" class="btn btn-primary">
          <Icon name="film" :size="16" />
          回到视频库
        </router-link>
        <router-link to="/experiments" class="btn btn-secondary">
          <Icon name="chart" :size="16" />
          查看实验报告
        </router-link>
      </div>
    </section>
  </div>
</template>

<style scoped>
.notfound-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: calc(100vh - var(--topbar-h) - 140px);
}

.notfound {
  display: flex;
  flex-direction: column;
  align-items: center;
  max-width: 560px;
  padding: 44px 32px 40px;
  text-align: center;
}

.notfound-code {
  margin-bottom: 10px;
  color: var(--primary);
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.18em;
}

.notfound h1 {
  font-size: 26px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.notfound-lead {
  max-width: 420px;
  margin-top: 10px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1.75;
}

.notfound-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 9px;
  margin-top: 22px;
}
</style>
