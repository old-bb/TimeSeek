<script setup lang="ts">
import { computed } from 'vue'
import type { Job, Video } from '../types'
import {
  CHANNEL_META,
  jobErrorMessage,
  jobStageMeta,
  jobStateMeta,
  normalizeChannels,
} from '../utils/labels'
import { fmtDateTime, fmtTime } from '../utils/format'
import Icon from './Icon.vue'
import VideoCover from './VideoCover.vue'

const props = defineProps<{
  video: Video
  job: Job
  cacheHit: boolean
  retrying: boolean
  pollError: string
}>()

const emit = defineEmits<{ (event: 'retry', id: string): void }>()

const watchLink = computed(() => `/watch/${encodeURIComponent(props.video.id)}`)
const handoutLink = computed(() => `/handout/${encodeURIComponent(props.video.id)}`)
const state = computed(() => props.job.state)
const stateMeta = computed(() => jobStateMeta(state.value))
const stage = computed(() => jobStageMeta(props.job.stage))

const isReady = computed(() => state.value === 'ready')
const isFailed = computed(() => state.value === 'failed' || state.value === 'interrupted')
const isProcessing = computed(() => state.value === 'queued' || state.value === 'processing')

const channels = computed(() => normalizeChannels(props.video.channels))
const warnings = computed(() =>
  Array.isArray(props.job.warnings)
    ? props.job.warnings.filter((item): item is string => typeof item === 'string' && item.trim() !== '')
    : [],
)

const durationText = computed(() => {
  if (props.video.duration_ms > 0) return fmtTime(props.video.duration_ms)
  return isProcessing.value ? '探测中' : '时长未知'
})

const stageTitle = computed(() => {
  if (state.value === 'queued') return '排队中，等待解析资源'
  if (state.value === 'processing') {
    return stage.value ? `正在${stage.value.label}` : '解析中'
  }
  return stateMeta.value.label
})

const elapsedVerb = computed(() => (state.value === 'queued' ? '已等待' : '已用'))
const errorCode = computed(() => props.job.error_code || 'UNKNOWN')
const errorMessage = computed(() => jobErrorMessage(props.job))
const retryDisabled = computed(() => props.retrying || props.job.retryable === false)
const retryTitle = computed(() =>
  props.job.retryable === false ? '该错误被标记为不可重试' : '重新提交解析任务',
)
</script>

<template>
  <article class="video-card" :class="`is-${state}`">
    <div class="cover-wrap">
      <router-link
        :to="watchLink"
        class="cover-link"
        :aria-label="`打开《${video.name}》的工作台`"
      >
        <VideoCover :video="video" />
      </router-link>
      <span class="cover-badge badge" :class="`badge-${stateMeta.tone}`">
        <span v-if="isProcessing" class="mini-pulse" aria-hidden="true"></span>
        <Icon v-else :name="isReady ? 'check-circle' : 'alert-triangle'" :size="13" />
        {{ stateMeta.label }}
      </span>
      <span class="cover-duration num"><Icon name="clock" :size="12" />{{ durationText }}</span>
    </div>

    <div class="video-body">
      <div class="video-head">
        <h3 class="video-title" :title="video.name">
          <router-link :to="watchLink" class="video-title-link">{{ video.name }}</router-link>
        </h3>
        <p class="video-meta">
          <span class="meta-item">
            <Icon name="clock" :size="13" />
            时长 {{ video.duration_ms > 0 ? fmtTime(video.duration_ms) : '—' }}
          </span>
          <span class="meta-sep" aria-hidden="true">·</span>
          <span class="meta-item">创建于 {{ fmtDateTime(video.created_at) }}</span>
        </p>
      </div>

      <div class="video-state">
        <!-- 已就绪：可用通道 + 缓存提示 + 警告 -->
        <template v-if="isReady">
          <div class="ready-row">
            <span class="state-label"><Icon name="check-circle" :size="15" />索引已就绪</span>
            <span class="channels">
              <span class="channels-cap">可用通道</span>
              <span
                v-for="ch in channels"
                :key="ch"
                class="badge"
                :class="ch === 'asr' ? 'badge-speech' : 'badge-evidence'"
                :title="`${CHANNEL_META[ch].full}（${ch}）`"
              >
                <Icon :name="CHANNEL_META[ch].icon" :size="13" />
                {{ CHANNEL_META[ch].label }}<span class="badge-code">{{ ch }}</span>
              </span>
              <span v-if="!channels.length" class="muted small">未识别到可用通道</span>
            </span>
          </div>
          <p v-if="cacheHit" class="cache-hint">
            <Icon name="sparkles" :size="14" />
            <span>已有可复用索引</span>
            <span class="cache-code mono">cache_hit</span>
          </p>
          <ul v-if="warnings.length" class="warn-list">
            <li v-for="(warning, index) in warnings" :key="index">
              <Icon name="info" :size="12" />
              <span>{{ warning }}</span>
            </li>
          </ul>
        </template>

        <!-- 失败 / 中断 -->
        <template v-else-if="isFailed">
          <div class="fail-box">
            <div class="fail-head">
              <span class="fail-title">
                <Icon
                  :name="state === 'interrupted' ? 'alert-circle' : 'alert-triangle'"
                  :size="15"
                />
                {{ stateMeta.label }}
              </span>
              <span class="code-chip">{{ errorCode }}</span>
            </div>
            <p class="fail-msg">{{ errorMessage }}</p>
            <ul v-if="warnings.length" class="warn-list">
              <li v-for="(warning, index) in warnings" :key="index">
                <Icon name="info" :size="12" />
                <span>{{ warning }}</span>
              </li>
            </ul>
            <p v-if="job.retryable === false" class="retry-note">
              该错误被标记为不可重试，重试按钮已禁用。
            </p>
            <p v-if="pollError" class="poll-error">
              <Icon name="alert-circle" :size="12" />
              状态刷新失败：{{ pollError }}
            </p>
          </div>
        </template>

        <!-- 排队 / 解析中：阶段 + 已用时间，不伪造百分比 -->
        <template v-else>
          <div class="job-box">
            <div class="job-line">
              <span class="job-stage">
                <span class="pulse-dot" aria-hidden="true"></span>
                {{ stageTitle }}
              </span>
              <span v-if="stage" class="code-chip">{{ stage.code }}</span>
              <span class="job-elapsed num">
                <Icon name="clock" :size="13" />
                {{ elapsedVerb }} {{ fmtTime(job.elapsed_ms) }}
              </span>
            </div>
            <div
              class="indeterminate"
              role="progressbar"
              aria-label="解析进行中，不显示百分比"
            >
              <span></span>
            </div>
            <p class="job-hint">阶段来自服务端；不显示推测的百分比，完成后自动更新。</p>
            <p v-if="cacheHit" class="cache-hint">
              <Icon name="sparkles" :size="14" />
              <span>已有可复用索引</span>
              <span class="cache-code mono">cache_hit</span>
            </p>
            <ul v-if="warnings.length" class="warn-list">
              <li v-for="(warning, index) in warnings" :key="index">
                <Icon name="info" :size="12" />
                <span>{{ warning }}</span>
              </li>
            </ul>
            <p v-if="pollError" class="poll-error">
              <Icon name="alert-circle" :size="12" />
              状态刷新失败，正在自动重试：{{ pollError }}
            </p>
          </div>
        </template>
      </div>

      <div class="video-actions">
        <template v-if="isReady">
          <router-link :to="watchLink" class="btn btn-primary btn-sm">
            打开工作台
            <Icon name="arrow-right" :size="14" />
          </router-link>
          <router-link :to="handoutLink" class="btn btn-secondary btn-sm" :title="`把《${video.name}》变成可下载的配套讲义`">
            <Icon name="list" :size="14" />
            配套讲义
          </router-link>
          <span class="action-note">检索证据 · 回看原片 · 配套讲义</span>
        </template>
        <template v-else-if="isFailed">
          <button
            type="button"
            class="btn btn-secondary btn-sm"
            :disabled="retryDisabled"
            :title="retryTitle"
            @click="emit('retry', video.id)"
          >
            <span v-if="retrying" class="spinner" aria-hidden="true"></span>
            <Icon v-else name="refresh" :size="14" />
            {{ retrying ? '正在重试…' : '重试解析' }}
          </button>
          <router-link :to="watchLink" class="btn btn-ghost btn-sm">
            查看详情
            <Icon name="chevron-right" :size="13" />
          </router-link>
        </template>
        <template v-else>
          <router-link :to="watchLink" class="btn btn-secondary btn-sm">
            继续查看
            <Icon name="arrow-right" :size="14" />
          </router-link>
          <span class="action-note">解析完成后可检索</span>
        </template>
      </div>
    </div>
  </article>
</template>

<style scoped>
.video-card {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  background: var(--surface);
  box-shadow: var(--shadow);
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.video-card:hover {
  transform: translateY(-3px);
  border-color: #d8dcea;
  box-shadow: var(--shadow-lg);
}

.cover-wrap {
  position: relative;
  flex: none;
  background: #e9ebf5;
}

.cover-link {
  display: block;
  color: inherit;
  text-decoration: none;
}

.cover-link:focus-visible {
  outline-offset: -3px;
  border-radius: var(--radius-lg);
}

.cover-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 4;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.12);
}

.cover-duration {
  position: absolute;
  right: 10px;
  bottom: 10px;
  z-index: 4;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 24px;
  padding: 0 8px;
  border-radius: 7px;
  background: rgba(15, 23, 42, 0.74);
  color: #fff;
  font-size: 12px;
  font-weight: 600;
  line-height: 1;
  backdrop-filter: blur(4px);
}

.video-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 11px;
  padding: 15px 17px 17px;
}

.video-head {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.video-title {
  display: -webkit-box;
  overflow: hidden;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  font-size: 16px;
  font-weight: 700;
  line-height: 1.42;
  letter-spacing: -0.005em;
}

.video-title-link {
  color: var(--ink);
  text-decoration: none;
  transition: color 0.16s ease;
}

.video-title-link:hover {
  color: var(--primary-strong);
}

.video-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 3px 6px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.5;
}

.meta-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.meta-sep {
  color: var(--muted-2);
}

.video-state {
  min-width: 0;
}

.ready-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px 10px;
}

.state-label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--ok);
  font-size: 13px;
  font-weight: 700;
}

.channels {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
}

.channels-cap {
  color: var(--muted);
  font-size: 12px;
  margin-right: 1px;
}

.badge-code {
  margin-left: 1px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 500;
  opacity: 0.62;
}

.small {
  font-size: 12px;
}

.cache-hint {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 8px;
  color: var(--evidence-strong);
  font-size: 12.5px;
  font-weight: 600;
}

.cache-code {
  padding: 1px 5px;
  border-radius: 5px;
  background: var(--evidence-soft);
  border: 1px solid var(--evidence-border);
  font-size: 10.5px;
  font-weight: 500;
}

.warn-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 8px;
  color: var(--warn);
  font-size: 12px;
  line-height: 1.5;
}

.warn-list li {
  display: flex;
  align-items: flex-start;
  gap: 5px;
}

.warn-list li > .app-icon {
  margin-top: 2px;
  flex: none;
}

.fail-box {
  padding: 11px 12px;
  border: 1px solid var(--danger-border);
  border-radius: 12px;
  background: var(--danger-soft);
}

.is-interrupted .fail-box {
  border-color: var(--warn-border);
  background: var(--warn-soft);
}

.fail-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 8px;
}

.fail-title {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--danger-strong);
  font-size: 13px;
  font-weight: 700;
}

.is-interrupted .fail-title {
  color: var(--warn);
}

.fail-msg {
  margin-top: 5px;
  color: #7f1d1d;
  font-size: 12.5px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

.is-interrupted .fail-msg {
  color: #8a4b0a;
}

.retry-note {
  margin-top: 7px;
  color: var(--muted);
  font-size: 12px;
}

.poll-error {
  display: flex;
  align-items: flex-start;
  gap: 4px;
  margin-top: 7px;
  color: var(--warn);
  font-size: 12px;
  line-height: 1.5;
}

.poll-error > .app-icon {
  margin-top: 2px;
  flex: none;
}

.job-box {
  min-width: 0;
}

.job-line {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px 8px;
}

.job-stage {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--ink-2);
  font-size: 13px;
  font-weight: 700;
}

.pulse-dot,
.mini-pulse {
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--primary);
  box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.16);
  animation: ts-pulse 1.5s ease-in-out infinite;
  flex: none;
}

.mini-pulse {
  width: 6px;
  height: 6px;
  box-shadow: none;
}

.job-elapsed {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
  color: var(--muted);
  font-size: 12.5px;
  white-space: nowrap;
}

.indeterminate {
  position: relative;
  height: 5px;
  margin-top: 9px;
  overflow: hidden;
  border-radius: 999px;
  background: #e9ebf6;
}

.indeterminate > span {
  position: absolute;
  top: 0;
  bottom: 0;
  left: -38%;
  width: 38%;
  border-radius: 999px;
  background: linear-gradient(90deg, #818cf8, #4f46e5);
  animation: ts-indeterminate 1.7s ease-in-out infinite;
}

.job-hint {
  margin-top: 7px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

.video-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: auto;
  padding-top: 2px;
}

.action-note {
  color: var(--muted-2);
  font-size: 12px;
}

@media (max-width: 480px) {
  .video-body {
    padding: 13px 14px 15px;
  }
}
/* ===== 2026-12 视觉升级：像书架上的卡片，而不是 SaaS 模板 ===== */

.video-card {
  overflow: visible;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.video-card:hover {
  transform: translateY(-3px);
  border-color: transparent;
  box-shadow: none;
}

.cover-wrap {
  overflow: hidden;
  border-radius: 12px;
  background: #241f19;
  box-shadow: 0 1px 2px rgba(31, 28, 23, 0.08), 0 18px 32px -24px rgba(31, 28, 23, 0.55);
  transition: box-shadow 0.25s ease;
}

.video-card:hover .cover-wrap {
  box-shadow: 0 2px 4px rgba(31, 28, 23, 0.08), 0 26px 42px -24px rgba(31, 28, 23, 0.6);
}

.cover-link:focus-visible {
  border-radius: 12px;
}

.cover-badge {
  top: 11px;
  right: 11px;
  border-color: transparent !important;
  background: rgba(31, 28, 23, 0.72) !important;
  color: #fbf7ee !important;
  backdrop-filter: blur(6px);
  box-shadow: none;
  font-size: 11px;
  font-weight: 500;
}

.video-card.is-ready .cover-badge {
  display: none;
}

.cover-duration {
  right: 11px;
  bottom: 11px;
  border-radius: 5px;
  background: rgba(24, 21, 17, 0.72);
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 500;
  letter-spacing: 0.02em;
  backdrop-filter: blur(6px);
}

.video-body {
  gap: 8px;
  padding: 14px 2px 0;
}

.video-head {
  gap: 0;
}

.video-title {
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 900;
  line-height: 1.4;
  letter-spacing: -0.005em;
}

.video-meta {
  display: none;
}

.video-state {
  min-height: 0;
}

.ready-row {
  gap: 6px;
}

.state-label,
.channels-cap,
.badge-code,
.cache-code {
  display: none;
}

.ready-row .badge {
  padding: 1px 7px;
  border-radius: 4px;
  background: transparent;
  font-size: 11px;
  font-weight: 500;
}

.ready-row .badge-speech {
  color: var(--speech);
  border-color: var(--speech-border);
}

.ready-row .badge-evidence {
  color: var(--evidence-strong);
  border-color: var(--evidence-border);
}

.cache-hint {
  margin-top: 4px;
  font-size: 11.5px;
  font-weight: 500;
}

.job-hint {
  display: none;
}

.video-actions {
  gap: 14px;
  margin-top: 2px;
  padding-top: 11px;
  border-top: 1px solid var(--border);
}

.video-actions .btn-primary {
  height: 28px;
  padding: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 600;
}

.video-actions .btn-primary:hover:not(:disabled) {
  background: transparent;
  color: var(--primary-strong);
}

.video-actions .btn-primary .app-icon {
  transition: transform 0.18s ease;
}

.video-actions .btn-primary:hover .app-icon {
  transform: translateX(2px);
}

.action-note {
  display: none;
}

.video-card.is-processing .video-body,
.video-card.is-failed .video-body {
  min-height: 150px;
}

.video-card.is-processing .video-actions,
.video-card.is-failed .video-actions {
  border-top-color: transparent;
  padding-top: 2px;
}
</style>
