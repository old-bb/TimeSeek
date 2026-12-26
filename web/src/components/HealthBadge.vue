<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { errorInfo, getHealth } from '../api'
import type { ErrorInfo } from '../api'
import type { Health } from '../types'
import Icon from './Icon.vue'

/**
 * 顶部品牌栏的服务健康小标识：每 30 秒探测 GET /api/health。
 * 点击展开详情：版本、离线模式、ASR / OCR / 向量模型就绪情况与设备。
 */
type HealthState = 'loading' | 'ok' | 'degraded' | 'down'

const POLL_MS = 30_000

const health = ref<Health | null>(null)
const state = ref<HealthState>('loading')
const lastError = ref<ErrorInfo | null>(null)
const refreshing = ref(false)
const panelOpen = ref(false)
const root = ref<HTMLElement | null>(null)

let timer: number | null = null
let inflight: AbortController | null = null
let disposed = false

const models = computed(() => {
  const h = health.value
  if (!h) return []
  return [
    { key: 'asr', label: '语音转写 ASR', icon: 'volume', ready: Boolean(h.asr_ready), device: h.asr_device },
    { key: 'ocr', label: '画面文字 OCR', icon: 'screen', ready: Boolean(h.ocr_ready), device: '' },
    { key: 'embed', label: '向量检索 BGE', icon: 'sparkles', ready: Boolean(h.embed_ready), device: h.embed_device },
  ]
})

const readyCount = computed(() => models.value.filter((item) => item.ready).length)

const label = computed(() => {
  if (state.value === 'loading') return '服务检测中'
  if (state.value === 'down') return '后端未连接'
  if (state.value === 'degraded') return '部分模型未就绪'
  return health.value?.offline ? '服务在线 · 离线' : '服务在线'
})

const summary = computed(() => {
  if (state.value === 'loading') return '正在检测后端服务与模型状态…'
  if (state.value === 'down') return '无法连接后端服务'
  if (state.value === 'degraded') return `后端在线，模型就绪 ${readyCount.value}/3`
  return '后端与模型均已就绪'
})

const pillTitle = computed(() => {
  if (state.value === 'down') return '无法连接后端服务，点击查看详情'
  if (state.value === 'loading') return '正在检测服务健康状态'
  const h = health.value
  if (!h) return '服务健康状态'
  return `TimeSeek ${h.version} · ASR ${h.asr_ready ? '就绪' : '未就绪'} · OCR ${
    h.ocr_ready ? '就绪' : '未就绪'
  } · 向量 ${h.embed_ready ? '就绪' : '未就绪'} · 点击查看详情`
})

const panelNote = computed(() => {
  if (state.value === 'ok') return '服务运行正常，可以导入视频并检索证据。'
  if (state.value === 'degraded') {
    return '后端在线，但部分模型尚未就绪；此时导入或检索可能失败，请稍候重试。'
  }
  if (state.value === 'down') return '请确认 FastAPI 服务已在 127.0.0.1:8000 启动。'
  return '正在检测服务状态…'
})

async function refresh(): Promise<void> {
  if (disposed) return
  inflight?.abort()
  const controller = new AbortController()
  inflight = controller
  refreshing.value = true
  try {
    const result = await getHealth(controller.signal)
    if (disposed || inflight !== controller) return
    health.value = result
    lastError.value = null
    state.value =
      result.asr_ready && result.ocr_ready && result.embed_ready ? 'ok' : 'degraded'
  } catch (err) {
    if (disposed || inflight !== controller) return
    if ((err as { name?: string })?.name === 'AbortError') return
    lastError.value = errorInfo(err)
    health.value = null
    state.value = 'down'
  } finally {
    if (inflight === controller) {
      inflight = null
      refreshing.value = false
    }
  }
}

function onDocumentPointerDown(event: PointerEvent): void {
  if (!panelOpen.value) return
  const target = event.target as Node | null
  if (target && root.value && !root.value.contains(target)) panelOpen.value = false
}

function onDocumentKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && panelOpen.value) {
    panelOpen.value = false
  }
}

onMounted(() => {
  void refresh()
  timer = window.setInterval(() => {
    if (!document.hidden && !panelOpen.value) void refresh()
  }, POLL_MS)
  document.addEventListener('pointerdown', onDocumentPointerDown)
  document.addEventListener('keydown', onDocumentKeydown)
})

onBeforeUnmount(() => {
  disposed = true
  if (timer !== null) {
    window.clearInterval(timer)
    timer = null
  }
  inflight?.abort()
  inflight = null
  document.removeEventListener('pointerdown', onDocumentPointerDown)
  document.removeEventListener('keydown', onDocumentKeydown)
})
</script>

<template>
  <div ref="root" class="health">
    <button
      type="button"
      class="health-pill"
      :class="`is-${state}`"
      :title="pillTitle"
      :aria-label="`服务健康：${label}。点击查看详情`"
      aria-haspopup="true"
      :aria-expanded="panelOpen"
      @click="panelOpen = !panelOpen"
    >
      <span class="health-dot" aria-hidden="true"></span>
      <span class="health-label">{{ label }}</span>
      <Icon name="chevron-down" :size="13" class="health-caret" :class="{ open: panelOpen }" />
    </button>

    <Transition name="fade">
      <div v-if="panelOpen" class="health-panel" role="region" aria-label="服务健康详情">
        <div class="health-panel-head">
          <div>
            <p class="health-panel-title">服务健康</p>
            <p class="health-panel-sub">{{ summary }}</p>
          </div>
          <button
            type="button"
            class="btn btn-ghost btn-icon health-refresh"
            :disabled="refreshing"
            aria-label="重新检测服务健康"
            title="立即重新检测"
            @click="refresh"
          >
            <Icon name="refresh" :size="16" :class="{ 'is-spinning': refreshing }" />
          </button>
        </div>

        <template v-if="health">
          <dl class="health-rows">
            <div class="health-row">
              <dt>版本</dt>
              <dd class="mono">{{ health.version }}</dd>
            </div>
            <div class="health-row">
              <dt>运行模式</dt>
              <dd>
                <span class="badge" :class="health.offline ? 'badge-info' : 'badge-neutral'">
                  {{ health.offline ? '离线 · 本机模型' : '在线' }}
                </span>
              </dd>
            </div>
            <div v-for="model in models" :key="model.key" class="health-row">
              <dt>
                <Icon :name="model.icon" :size="14" />
                <span>{{ model.label }}</span>
              </dt>
              <dd>
                <span class="model-state" :class="model.ready ? 'is-on' : 'is-off'">
                  <Icon :name="model.ready ? 'check-circle' : 'alert-circle'" :size="13" />
                  {{ model.ready ? '就绪' : '未就绪' }}
                </span>
                <span v-if="model.device" class="health-device mono">{{ model.device }}</span>
              </dd>
            </div>
          </dl>
          <p class="health-note">
            <Icon name="info" :size="13" />
            <span>{{ panelNote }}</span>
          </p>
        </template>

        <div v-else-if="lastError" class="health-down-body">
          <div class="banner banner-danger">
            <Icon name="alert-triangle" :size="16" />
            <div class="banner-body">
              <p class="banner-title">无法连接后端服务</p>
              <p>{{ lastError.message }}</p>
              <p class="health-down-code mono">{{ lastError.code }}</p>
            </div>
          </div>
          <p class="health-note">
            <Icon name="info" :size="13" />
            <span>请确认 TimeSeek 后端已在 http://127.0.0.1:8000 启动，然后点击右上角刷新。</span>
          </p>
        </div>

        <p v-else class="health-note">
          <span class="spinner" aria-hidden="true"></span>
          <span>正在检测服务状态…</span>
        </p>

        <p class="health-foot">每 30 秒自动检测一次 · 数据来自 GET /api/health</p>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.health {
  position: relative;
  flex: none;
}

.health-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 32px;
  padding: 0 10px 0 11px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.82);
  color: var(--ink-2);
  font-size: 12.5px;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  transition: border-color 0.18s ease, background-color 0.18s ease, box-shadow 0.18s ease;
}

.health-pill:hover {
  border-color: var(--border-strong);
  background: #fff;
  box-shadow: var(--shadow-sm);
}

.health-pill.is-ok {
  border-color: #c9ead5;
  background: #f4fdf7;
  color: #166534;
}

.health-pill.is-degraded {
  border-color: var(--warn-border);
  background: var(--warn-soft);
  color: #92400e;
}

.health-pill.is-down {
  border-color: var(--danger-border);
  background: var(--danger-soft);
  color: var(--danger-strong);
}

.health-dot {
  position: relative;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #94a3b8;
  flex: none;
}

.is-ok .health-dot {
  background: #22c55e;
  box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.14);
}

.is-degraded .health-dot {
  background: var(--evidence);
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.16);
}

.is-down .health-dot {
  background: #ef4444;
  box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.14);
}

.is-loading .health-dot {
  background: #94a3b8;
  animation: ts-pulse 1.3s ease-in-out infinite;
}

.health-caret {
  opacity: 0.55;
  transition: transform 0.18s ease;
}

.health-caret.open {
  transform: rotate(180deg);
}

.health-panel {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  z-index: 80;
  width: 322px;
  max-width: calc(100vw - 24px);
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: #fff;
  box-shadow: var(--shadow-lg);
  animation: ts-rise 0.18s ease both;
}

.health-panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 12px;
}

.health-panel-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--ink);
}

.health-panel-sub {
  margin-top: 2px;
  font-size: 12px;
  color: var(--muted);
}

.health-refresh {
  width: 30px;
  height: 30px;
  margin: -2px -4px 0 0;
  color: var(--muted);
}

.is-spinning {
  animation: ts-spin 0.8s linear infinite;
}

.health-rows {
  display: flex;
  flex-direction: column;
  gap: 0;
  border-top: 1px solid var(--border);
}

.health-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 36px;
  padding: 7px 0;
  border-bottom: 1px solid var(--border);
  font-size: 12.5px;
}

.health-row dt {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--muted);
  white-space: nowrap;
}

.health-row dd {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 6px;
  text-align: right;
  color: var(--ink-2);
  font-weight: 600;
}

.model-state {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  font-weight: 600;
}

.model-state.is-on {
  color: var(--ok);
}

.model-state.is-off {
  color: var(--warn);
}

.health-device {
  padding: 1px 6px;
  border-radius: 5px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  color: var(--muted);
  font-weight: 500;
  font-size: 11px;
}

.health-note {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 10px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.55;
}

.health-note > .app-icon,
.health-note > .spinner {
  margin-top: 3px;
  flex: none;
}

.health-down-body {
  margin-top: 4px;
}

.health-down-code {
  display: inline-block;
  margin-top: 4px;
  font-size: 11px;
  opacity: 0.8;
}

.health-foot {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px dashed var(--border);
  color: var(--muted-2);
  font-size: 11px;
  line-height: 1.5;
}

@media (max-width: 700px) {
  .health-pill {
    height: 30px;
    font-size: 12px;
  }
}
/* ===== 2026-12 视觉升级 ===== */

.health-pill {
  height: 32px;
  padding: 0 8px;
  border: 1px solid transparent;
  border-radius: 6px;
  background: transparent;
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 500;
  gap: 6px;
}

.health-pill:hover {
  border-color: var(--border);
  background: var(--surface);
  color: var(--ink);
}

.health-caret {
  opacity: 0.5;
}

.health-panel {
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: var(--shadow-lg);
}

.health-panel-title {
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 900;
  letter-spacing: -0.01em;
}

.health-panel-sub {
  display: none;
}

.health-panel-head {
  align-items: center;
}

.health-row dt {
  color: var(--muted);
  font-size: 11.5px;
}

.health-row dd {
  font-size: 12px;
}

.health-note,
.health-foot {
  display: none;
}

.health-down-body {
  padding-top: 4px;
}
</style>
