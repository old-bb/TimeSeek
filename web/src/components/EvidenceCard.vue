<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { frameImageUrl } from '../api'
import type { Hit, SearchStatus } from '../types'
import { CHANNEL_META, hitKey } from '../utils/labels'
import { clamp01, fmtScore, fmtTime, fmtTimePrecise } from '../utils/format'
import { tidyOcrText } from '../utils/text'
import Icon from './Icon.vue'

/**
 * 证据卡：时间 + 主证据原文 + 同窗上下文；点击卡片或「跳到证据」由父组件完成 seek。
 * 详情区（按需展开）给出关键帧、窗口 / 锚点 / 预播点与三路分数（保留三位小数）。
 */
const props = defineProps<{
  hit: Hit
  index: number
  videoId: string
  rev: string
  selected: boolean
  status: SearchStatus
}>()

const emit = defineEmits<{ (event: 'select', hit: Hit): void }>()

const expanded = ref(false)
const contextExpanded = ref(false)
const frameLoaded = ref(false)
const frameError = ref(false)

const isWeak = computed(() => props.status === 'weak')
const sourceMeta = computed(() => CHANNEL_META[props.hit.source] ?? { label: props.hit.source, full: props.hit.source, icon: 'info' })
const primaryText = computed(() => {
  const raw = props.hit.source === 'asr' ? props.hit.asr_text : props.hit.ocr_text
  // 画面证据是 OCR 原文：展示时清掉 0/1 网格等噪声；原始值仍在 hit.ocr_text 里
  return props.hit.source === 'ocr' ? tidyOcrText(raw) : (raw ?? '').trim()
})
const primaryMissing = computed(() => primaryText.value === '')
const contextText = computed(() => {
  const raw = props.hit.source === 'asr' ? props.hit.ocr_text : props.hit.asr_text
  return props.hit.source === 'asr' ? tidyOcrText(raw) : (raw ?? '').trim()
})
const contextLong = computed(() => contextText.value.length > 110)
const frameCaptionText = computed(() => tidyOcrText(props.hit.ocr_text))
const contextMeta = computed(() =>
  props.hit.source === 'asr'
    ? { label: '同窗画面', code: 'ocr', icon: 'screen' }
    : { label: '同窗语音', code: 'asr', icon: 'volume' },
)

const frameSrc = computed(() => {
  if (!props.hit.frame_id || !props.rev) return ''
  return frameImageUrl(props.videoId, props.hit.frame_id, props.rev)
})

const scoreItems = computed(() => [
  { key: 'asr', label: '语音分数', code: 'asr', tone: 'speech', value: props.hit.scores?.asr ?? null },
  { key: 'ocr', label: '画面分数', code: 'ocr', tone: 'evidence', value: props.hit.scores?.ocr ?? null },
  { key: 'final', label: '最终分数', code: 'final', tone: 'primary', value: props.hit.scores?.final ?? null },
])

watch(
  () => props.hit,
  () => {
    expanded.value = false
    contextExpanded.value = false
    frameLoaded.value = false
    frameError.value = false
  },
)

function onFrameLoad(): void {
  frameLoaded.value = true
  frameError.value = false
}

function onFrameError(): void {
  frameError.value = true
  frameLoaded.value = false
}

function select(): void {
  emit('select', props.hit)
}
</script>

<template>
  <article
    class="evidence-card"
    :class="[
      `source-${hit.source}`,
      { 'is-selected': selected, 'is-weak': isWeak },
    ]"
    :data-hit-key="hitKey(hit)"
    :aria-label="`证据 ${index + 1}：${sourceMeta.full}，锚点 ${fmtTimePrecise(hit.anchor_ms)}`"
    @click="select"
  >
    <header class="ev-head">
      <div class="ev-head-left">
        <span class="ev-rank num" aria-hidden="true">{{ String(index + 1).padStart(2, '0') }}</span>
        <span class="badge" :class="hit.source === 'asr' ? 'badge-speech' : 'badge-evidence'">
          <Icon :name="sourceMeta.icon" :size="13" />
          {{ sourceMeta.label }}证据
        </span>
        <span v-if="selected" class="selected-flag">已选中</span>
      </div>
      <span class="ev-anchor num">
        <Icon name="target" :size="12" />
        {{ fmtTimePrecise(hit.anchor_ms) }}
      </span>
    </header>

    <div class="ev-text">
      <p class="ev-primary" :class="{ 'is-missing': primaryMissing }">
        {{ primaryMissing ? `（该${sourceMeta.label}证据未返回文本）` : primaryText }}
      </p>
    </div>

    <div class="ev-meta-row">
      <span class="ev-window num">{{ fmtTime(hit.start_ms) }} – {{ fmtTime(hit.end_ms) }}</span>
    </div>

    <div v-if="contextText" class="ev-context" :class="`context-${contextMeta.code}`">
      <span class="ctx-label">
        <Icon :name="contextMeta.icon" :size="12" />
        {{ contextMeta.label }}
      </span>
      <p class="ctx-text" :class="{ 'is-clamped': contextLong && !contextExpanded }">{{ contextText }}</p>
      <button
        v-if="contextLong"
        type="button"
        class="ctx-toggle"
        :aria-expanded="contextExpanded"
        @click.stop="contextExpanded = !contextExpanded"
      >
        {{ contextExpanded ? '收起' : '展开全文' }}
      </button>
    </div>

    <div class="ev-actions">
      <button
        type="button"
        class="btn btn-sm ev-jump"
        :class="selected ? 'btn-primary' : 'btn-secondary'"
        :aria-label="`跳到证据 ${index + 1}，从 ${fmtTimePrecise(hit.seek_ms)} 开始播放`"
        @click.stop="select"
      >
        <Icon name="play" :size="12" />
        回到原片
      </button>
      <button
        type="button"
        class="ev-detail-toggle"
        :aria-expanded="expanded"
        :aria-controls="`ev-detail-${index}`"
        @click.stop="expanded = !expanded"
      >
        {{ expanded ? '收起' : '详情与关键帧' }}
        <Icon
          name="chevron-down"
          :size="13"
          class="toggle-caret"
          :class="{ open: expanded }"
        />
      </button>
    </div>

    <div v-if="expanded" :id="`ev-detail-${index}`" class="ev-detail" @click.stop>
      <div class="ev-detail-grid">
        <div class="ev-frame">
          <div class="ev-frame-box" :class="{ 'has-image': frameLoaded && !frameError }">
            <img
              v-if="frameSrc && !frameError"
              :src="frameSrc"
              :alt="`证据 ${index + 1} 对应的关键帧画面`"
              loading="lazy"
              decoding="async"
              @load="onFrameLoad"
              @error="onFrameError"
            />
            <div v-if="!frameLoaded || frameError" class="ev-frame-fallback">
              <Icon name="image" :size="24" />
              <span>{{
                frameError
                  ? '关键帧加载失败'
                  : frameSrc
                    ? '正在加载关键帧…'
                    : '该证据没有关联关键帧'
              }}</span>
            </div>
          </div>
          <p class="ev-frame-caption">
            <template v-if="hit.frame_id">关键帧 · 画面文字：{{ frameCaptionText || '无' }}</template>
            <template v-else>该证据来自语音，无关联关键帧</template>
          </p>
        </div>

        <dl class="ev-facts">
          <div class="fact">
            <dt>窗口</dt>
            <dd><span class="num">{{ fmtTime(hit.start_ms) }} – {{ fmtTime(hit.end_ms) }}</span></dd>
          </div>
          <div class="fact">
            <dt>锚点</dt>
            <dd><span class="num">{{ fmtTimePrecise(hit.anchor_ms) }}</span></dd>
          </div>
          <div class="fact">
            <dt>跳转起点</dt>
            <dd><span class="num">{{ fmtTimePrecise(hit.seek_ms) }}</span></dd>
          </div>
          <div class="fact">
            <dt>来源</dt>
            <dd><span>{{ sourceMeta.full }}</span></dd>
          </div>
        </dl>
      </div>

      <div class="ev-scores">
        <div v-for="score in scoreItems" :key="score.key" class="score-row">
          <span class="score-label">
            <span class="score-dot" :class="`dot-${score.tone}`" aria-hidden="true"></span>
            {{ score.label }}
          </span>
          <span class="score-track" aria-hidden="true">
            <span
              class="score-fill"
              :class="`fill-${score.tone}`"
              :style="{ width: `${clamp01(score.value) * 100}%` }"
            ></span>
          </span>
          <span class="score-value num">{{ fmtScore(score.value) }}</span>
        </div>
        <p class="score-note">
          <span>相似度保留三位小数，仅用于排序，不是正确概率。请以原片为准。</span>
        </p>
      </div>
    </div>
  </article>
</template>

<style scoped>
.evidence-card {
  --src: var(--evidence);
  --src-strong: var(--evidence-strong);
  --src-soft: var(--evidence-soft);
  position: relative;
  padding: 14px 15px 13px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
  cursor: pointer;
  transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease,
    background-color 0.18s ease;
}

.evidence-card.source-asr {
  --src: var(--speech);
  --src-strong: var(--speech);
  --src-soft: var(--speech-soft);
}

.evidence-card:hover {
  border-color: #cfd4e5;
  box-shadow: var(--shadow);
  transform: translateY(-1px);
}

.evidence-card.is-selected {
  border-color: var(--primary);
  background: linear-gradient(180deg, #ffffff 0%, #fbfbff 100%);
  box-shadow: 0 0 0 2px var(--primary), 0 12px 28px rgba(79, 70, 229, 0.16);
}

.evidence-card.is-selected:hover {
  border-color: var(--primary);
  transform: none;
}

.ev-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 6px 10px;
}

.ev-head-left {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 7px;
  min-width: 0;
}

.ev-rank {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 26px;
  border-radius: 8px;
  background: var(--surface-3);
  color: var(--ink-2);
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 700;
  transition: background-color 0.18s ease, color 0.18s ease;
}

.is-selected .ev-rank {
  background: var(--primary);
  color: #fff;
}

.badge-code {
  margin-left: 1px;
  font-size: 10.5px;
  font-weight: 500;
  opacity: 0.65;
}

.selected-flag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--primary-strong);
  font-size: 11.5px;
  font-weight: 700;
  white-space: nowrap;
}

.ev-anchor {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--muted);
  font-size: 12px;
  white-space: nowrap;
}

.ev-anchor > .app-icon {
  color: var(--evidence);
}

.ev-text {
  margin: 10px 0 7px;
  padding: 2px 0 2px 11px;
  border-left: 3px solid var(--src);
}

.ev-primary {
  color: var(--ink);
  font-size: 15px;
  font-weight: 600;
  line-height: 1.68;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.ev-primary.is-missing {
  color: var(--muted);
  font-weight: 500;
  font-style: italic;
}

.ev-meta-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 10px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

.ev-window {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  white-space: nowrap;
}

.ev-source-note {
  color: var(--muted-2);
}

.ev-context {
  margin-top: 9px;
  padding: 8px 10px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface-2);
}

.ev-context.context-asr {
  border-color: #d4ebe8;
  background: #f5fbfa;
}

.ev-context.context-ocr {
  border-color: #f5e6cb;
  background: #fffbf3;
}

.ctx-label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 3px;
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.01em;
}

.context-asr .ctx-label {
  color: var(--speech);
}

.context-ocr .ctx-label {
  color: var(--evidence-strong);
}

.ctx-code {
  font-size: 10px;
  font-weight: 500;
  opacity: 0.6;
}

.ctx-text {
  color: var(--ink-2);
  font-size: 12.5px;
  line-height: 1.62;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.ev-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 8px;
  margin-top: 11px;
}

.ev-jump {
  min-width: 102px;
  background: #fff;
}

.ev-jump.btn-primary {
  background: var(--primary);
  color: #fff;
  border-color: var(--primary);
  box-shadow: 0 4px 12px rgba(79, 70, 229, 0.22);
}

.ev-detail-toggle {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 32px;
  padding: 0 8px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--muted);
  font-size: 12.5px;
  font-weight: 600;
  transition: background-color 0.16s ease, color 0.16s ease;
}

.ev-detail-toggle:hover {
  background: var(--surface-3);
  color: var(--ink);
}

.toggle-caret {
  transition: transform 0.18s ease;
}

.toggle-caret.open {
  transform: rotate(180deg);
}

.ev-seek-hint {
  margin-left: auto;
  color: var(--muted-2);
  font-size: 11.5px;
  white-space: nowrap;
}

.ev-detail {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--border);
  cursor: default;
  animation: ts-rise 0.2s ease both;
}

.ev-detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.04fr) minmax(0, 0.96fr);
  gap: 12px;
  align-items: start;
}

.ev-frame-box {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: 11px;
  background: var(--surface-2);
}

.ev-frame-box.has-image {
  background: #0f1117;
}

.ev-frame-box img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.ev-frame-fallback {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 10px;
  color: var(--muted-2);
  font-size: 11.5px;
  text-align: center;
  line-height: 1.5;
}

.ev-frame-caption {
  margin-top: 6px;
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

.ev-facts {
  display: flex;
  flex-direction: column;
}

.fact {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  padding: 5px 0;
  border-bottom: 1px dashed var(--border);
  font-size: 12.5px;
  line-height: 1.45;
}

.fact:last-child {
  border-bottom: 0;
}

.fact dt {
  flex: none;
  color: var(--muted);
}

.fact dd {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 1px;
  min-width: 0;
  color: var(--ink-2);
  font-weight: 600;
  text-align: right;
}

.fact-raw {
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 500;
}

.ev-scores {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-top: 11px;
  padding: 10px 11px;
  border: 1px solid var(--border);
  border-radius: 11px;
  background: var(--surface-2);
}

.score-row {
  display: grid;
  grid-template-columns: 112px minmax(0, 1fr) 48px;
  align-items: center;
  gap: 8px;
}

.score-label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
}

.score-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex: none;
}

.dot-speech {
  background: var(--speech);
}
.dot-evidence {
  background: var(--evidence);
}
.dot-primary {
  background: var(--primary);
}

.score-code {
  color: var(--muted-2);
  font-size: 10px;
  font-weight: 500;
}

.score-track {
  display: block;
  height: 6px;
  overflow: hidden;
  border-radius: 999px;
  background: #e7e9f1;
}

.score-fill {
  display: block;
  height: 100%;
  min-width: 0;
  border-radius: inherit;
  transition: width 0.3s ease;
}

.fill-speech {
  background: linear-gradient(90deg, #2dd4bf, #0f766e);
}
.fill-evidence {
  background: linear-gradient(90deg, #fbbf24, #f59e0b);
}
.fill-primary {
  background: linear-gradient(90deg, #818cf8, #4f46e5);
}

.score-value {
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 12.5px;
  font-weight: 700;
  text-align: right;
}

.score-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 1px;
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.55;
}

.score-note > .app-icon {
  margin-top: 2px;
  flex: none;
}

.ev-ids {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 10px;
  margin-top: 8px;
  color: var(--muted-2);
  font-size: 10.5px;
}

@media (max-width: 520px) {
  .evidence-card {
    padding: 12px 12px 11px;
  }
  .ev-detail-grid {
    grid-template-columns: 1fr;
  }
  .ev-seek-hint {
    width: 100%;
    margin-left: 0;
  }
  .score-row {
    grid-template-columns: 104px minmax(0, 1fr) 44px;
  }
}
/* ===== 2026-12 视觉升级：证据卡 ===== */

.evidence-card {
  padding: 17px 18px 14px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: none;
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.evidence-card.source-asr {
  --src: var(--speech);
}

.evidence-card.source-ocr {
  --src: var(--evidence);
}

.evidence-card:hover {
  border-color: var(--border-strong);
  box-shadow: 0 14px 30px -28px rgba(31, 28, 23, 0.5);
  transform: none;
}

.evidence-card.is-selected,
.evidence-card.is-selected:hover {
  border-color: var(--ink);
  box-shadow: 0 0 0 1px var(--ink), 0 18px 34px -28px rgba(31, 28, 23, 0.55);
  background: #fdfbf6;
}

.evidence-card.is-weak:not(.is-selected) {
  border-color: var(--evidence-border);
}

.ev-head {
  gap: 6px 10px;
}

.ev-head-left {
  gap: 8px;
}

.ev-rank {
  width: 29px;
  height: 29px;
  border: 1px solid var(--border-strong);
  border-radius: 50%;
  background: transparent;
  color: var(--ink-2);
  font-family: var(--font-serif-num);
  font-size: 13px;
  font-weight: 700;
}

.is-selected .ev-rank {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--surface);
}

.ev-head .badge {
  padding: 1px 7px;
  border-radius: 4px;
  background: transparent;
  font-size: 11px;
  font-weight: 500;
}

.ev-head .badge-speech {
  color: var(--speech);
  border-color: var(--speech-border);
}

.ev-head .badge-evidence {
  color: var(--evidence-strong);
  border-color: var(--evidence-border);
}

.selected-flag {
  color: var(--primary-strong);
  font-size: 11px;
  font-weight: 500;
}

.ev-anchor {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 500;
}

.ev-anchor > .app-icon {
  color: var(--muted-2);
}

.ev-text {
  margin: 13px 0 8px;
  padding: 1px 0 1px 13px;
  border-left: 2px solid var(--src);
}

.ev-primary {
  color: var(--ink);
  font-size: 15px;
  font-weight: 500;
  line-height: 1.75;
}

.ev-meta-row {
  gap: 6px;
  margin-top: 0;
}

.ev-window {
  color: var(--muted-2);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 400;
}

.ev-source-note {
  display: none;
}

.ev-context {
  margin-top: 10px;
  padding: 10px 12px;
  border: 0;
  border-radius: 8px;
  background: var(--surface-2);
}

.ev-context.context-asr,
.ev-context.context-ocr {
  background: var(--surface-2);
}

.ctx-label {
  margin-bottom: 3px;
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.04em;
}

.context-asr .ctx-label,
.context-ocr .ctx-label {
  color: var(--muted);
}

.ctx-code {
  display: none;
}

.ctx-text {
  color: var(--ink-2);
  font-size: 12.5px;
  line-height: 1.72;
  overflow-wrap: anywhere;
}

.ctx-text.is-clamped {
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}

.ctx-toggle {
  display: inline-flex;
  align-items: center;
  margin-top: 5px;
  padding: 0;
  border: 0;
  border-bottom: 1px solid var(--border-strong);
  background: transparent;
  color: var(--muted);
  font-size: 11px;
  font-weight: 500;
  line-height: 1.6;
  cursor: pointer;
}

.ctx-toggle:hover {
  color: var(--primary-strong);
  border-color: var(--primary);
}

.ev-actions {
  gap: 15px;
  margin-top: 13px;
}

.ev-jump.btn-sm {
  height: 32px;
  padding: 0 12px;
  border-radius: 7px;
  font-size: 12.5px;
}

.ev-jump.btn-primary,
.ev-jump.btn-primary:hover:not(:disabled) {
  border-color: var(--ink);
  background: var(--ink);
  color: #fbf7ee;
  box-shadow: none;
}

.ev-jump.btn-primary:hover:not(:disabled) {
  border-color: var(--primary);
  background: var(--primary);
}

.ev-jump.btn-secondary {
  border-color: var(--border-strong);
  background: transparent;
  color: var(--ink-2);
  box-shadow: none;
}

.ev-detail-toggle {
  color: var(--muted);
  font-size: 12px;
  font-weight: 500;
}

.ev-detail-toggle:hover {
  color: var(--ink);
}

.ev-seek-hint {
  display: none;
}

.ev-detail {
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}

.ev-frame-box {
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--surface-2);
}

.ev-frame-caption {
  margin-top: 6px;
  color: var(--muted-2);
  font-size: 11px;
  line-height: 1.6;
}

.ev-facts {
  gap: 7px 14px;
}

.fact dt {
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.08em;
}

.fact dd {
  color: var(--ink-2);
  font-size: 12.5px;
}

.fact-raw {
  display: none;
}

.ev-scores {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
}

.score-label {
  color: var(--ink-2);
  font-size: 11.5px;
  font-weight: 500;
}

.score-value {
  font-family: var(--font-mono);
  font-size: 11.5px;
}

.score-track {
  background: var(--surface-3);
}

.fill-speech {
  background: var(--speech);
}

.fill-evidence {
  background: var(--evidence);
}

.fill-primary {
  background: var(--ink);
}

.score-note {
  margin-top: 8px;
  color: var(--muted-2);
  font-size: 10.5px;
  line-height: 1.6;
}

.ev-ids {
  display: none;
}
</style>
