<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { errorInfo, getLatestExperiment } from '../api'
import type { ErrorInfo } from '../api'
import type { Experiment, Metric, QuestionType, SearchMode, Trial } from '../types'
import {
  MODE_META,
  MODE_ORDER,
  QUESTION_TYPE_ORDER,
  normalizeThresholds,
  questionTypeLabel,
  sortTrials,
} from '../utils/labels'
import {
  clamp01,
  compactValue,
  firstFiniteNumber,
  fmtDateTime,
  fmtMs,
  fmtPercent,
  fmtScore,
  fmtTimePrecise,
  pickText,
} from '../utils/format'
import { tidyOcrText } from '../utils/text'
import Icon from '../components/Icon.vue'

/**
 * 实验报告页：只渲染 GET /api/experiments/latest 返回的真实数据，不补造任何指标。
 * - state=empty：展示运行命令与流程说明。
 * - state=ready：四模式核心对照表、分题型矩阵、逐题明细（筛选 / 展开 / 失败醒目标记）。
 * - 可选扩展字段 thresholds / config / calibration / split / notes / summary 与 trial 的
 *   type / intervals_ms / error_ms / latency_ms / hits / video_alias 均做了缺失容错。
 */

const CALIBRATE_CMD = 'python -m scripts.evaluate --split dev --calibrate'
const TEST_CMD = 'python -m scripts.evaluate --split test --frozen'

const experiment = ref<Experiment | null>(null)
const loading = ref(true)
const loadError = ref<ErrorInfo | null>(null)
const refreshError = ref('')
const refreshing = ref(false)
const copiedKey = ref<string | null>(null)

let copyTimer: number | null = null
let disposed = false

/* ============================== 加载 ============================== */

function normalizeExperiment(raw: Experiment): Experiment {
  const metrics = Array.isArray(raw?.metrics) ? raw.metrics : []
  const trials = Array.isArray(raw?.trials) ? raw.trials : []
  let state: 'empty' | 'ready'
  if (raw?.state === 'ready') state = 'ready'
  else if (raw?.state === 'empty') state = 'empty'
  else state = metrics.length || trials.length ? 'ready' : 'empty'
  return {
    ...raw,
    state,
    run_id: typeof raw?.run_id === 'string' ? raw.run_id : null,
    created_at: typeof raw?.created_at === 'string' ? raw.created_at : null,
    metrics,
    trials,
  }
}

async function load(silent = false): Promise<void> {
  if (disposed) return
  if (silent) refreshing.value = true
  else if (!experiment.value) loading.value = true
  try {
    const data = await getLatestExperiment()
    if (disposed) return
    experiment.value = normalizeExperiment(data)
    loadError.value = null
    refreshError.value = ''
  } catch (err) {
    if (disposed) return
    const info = errorInfo(err)
    if (experiment.value) refreshError.value = info.message
    else loadError.value = info
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

async function reload(): Promise<void> {
  loadError.value = null
  loading.value = true
  await load()
}

async function copyText(key: string, text: string): Promise<void> {
  let ok = false
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text)
      ok = true
    }
  } catch {
    ok = false
  }
  if (!ok) {
    try {
      const helper = document.createElement('textarea')
      helper.value = text
      helper.setAttribute('readonly', '')
      helper.style.position = 'fixed'
      helper.style.top = '-1000px'
      helper.style.opacity = '0'
      document.body.appendChild(helper)
      helper.select()
      ok = document.execCommand('copy')
      document.body.removeChild(helper)
    } catch {
      ok = false
    }
  }
  if (!ok) return
  copiedKey.value = key
  if (copyTimer !== null) window.clearTimeout(copyTimer)
  copyTimer = window.setTimeout(() => {
    copiedKey.value = null
    copyTimer = null
  }, 2200)
}

/* ============================== 顶层字段 ============================== */

const isEmpty = computed(() => experiment.value?.state === 'empty')
const isReady = computed(() => experiment.value?.state === 'ready')
const metrics = computed<Metric[]>(() => experiment.value?.metrics ?? [])
const trials = computed<Trial[]>(() => experiment.value?.trials ?? [])
const runId = computed(() => experiment.value?.run_id ?? null)
const createdAt = computed(() => experiment.value?.created_at ?? null)
const split = computed(() => {
  const raw = experiment.value?.split
  return typeof raw === 'string' ? raw.trim() : ''
})

const notes = computed<string[]>(() => {
  const raw = experiment.value?.notes
  if (!Array.isArray(raw)) return []
  return raw.filter((item): item is string => typeof item === 'string' && item.trim() !== '')
})

const CONFIG_LABELS: Record<string, string> = {
  models: '模型',
  model: '模型',
  'models.asr': 'ASR 模型',
  'models.ocr': 'OCR 模型',
  'models.embed': '向量模型',
  'models.embedding': '向量模型',
  'models.asr_model': 'ASR 模型',
  'models.ocr_model': 'OCR 模型',
  'models.embed_model': '向量模型',
  asr_model: 'ASR 模型',
  ocr_model: 'OCR 模型',
  embed_model: '向量模型',
  window_ms: '窗口宽度',
  step_ms: '窗口步长',
  window: '窗口',
  step: '步长',
  weights: '融合权重',
  fusion_weights: '融合权重',
  fusion: '融合权重',
  'fusion_weights.strong': '强通道权重',
  'fusion_weights.weak': '弱通道权重',
  'weights.strong': '强通道权重',
  'weights.weak': '弱通道权重',
  dedupe_ms: '去重距离',
  min_gap_ms: '去重距离',
  top_k: '默认 top_k',
  default_top_k: '默认 top_k',
  device: '设备',
  asr_device: 'ASR 设备',
  embed_device: '向量设备',
  revision: '模型修订',
  version: '版本',
  dataset: '数据集',
  seed: '随机种子',
  'pipeline_config.pipeline_version': '流水线版本',
  'pipeline_config.asr.repo': 'ASR 模型仓库',
  'pipeline_config.asr.revision': 'ASR 模型修订',
  'pipeline_config.asr.device': 'ASR 设备',
  'pipeline_config.asr.compute_type': 'ASR 计算精度',
  'pipeline_config.asr.language': 'ASR 语言',
  'pipeline_config.asr.beam_size': 'ASR beam',
  'pipeline_config.asr.vad_filter': 'ASR VAD',
  'pipeline_config.ocr.engine': 'OCR 引擎',
  'pipeline_config.ocr.sample_ms': 'OCR 采样间隔',
  'pipeline_config.ocr.force_ms': 'OCR 强制保留',
  'pipeline_config.ocr.mean_abs_diff': 'OCR 判页阈值',
  'pipeline_config.ocr.min_confidence': 'OCR 最低置信度',
  'pipeline_config.ocr.max_long_edge_px': 'OCR 最长边',
  'pipeline_config.embedding.repo': '向量模型仓库',
  'pipeline_config.embedding.revision': '向量模型修订',
  'pipeline_config.embedding.device': '向量设备',
  'pipeline_config.embedding.query_prefix': '查询指令前缀',
  'pipeline_config.embedding.max_chunk_tokens': '分块 token 上限',
  'pipeline_config.embedding.overlap_tokens': '分块重叠 tokens',
  'pipeline_config.embedding.normalize_embeddings': '向量归一化',
  'pipeline_config.rank.window_ms': '窗口宽度',
  'pipeline_config.rank.step_ms': '窗口步长',
  'pipeline_config.rank.dedup_ms': '去重距离',
  'pipeline_config.rank.preroll_ms': '预播提前量',
  'pipeline_config.rank.strong_weight': '强通道权重',
  'rank.window_ms': '窗口宽度',
  'rank.step_ms': '窗口步长',
  'rank.dedup_ms': '去重距离',
  'rank.preroll_ms': '预播提前量',
  'rank.strong_weight': '强通道权重',
  'rank.top_k': '默认 top_k',
  'rank.thresholds.keyword': '阈值 · 关键词',
  'rank.thresholds.asr': '阈值 · 仅语音',
  'rank.thresholds.ocr': '阈值 · 仅画面',
  'rank.thresholds.fusion': '阈值 · 语音+画面',
  config_hash: '配置哈希',
  questions_path: '题库路径',
  questions_sha256: '题库 SHA-256',
  videos_path: '视频清单路径',
  videos_used: '使用视频',
  repeats: '重复轮数',
  python: 'Python',
}

const CALIBRATION_LABELS: Record<string, string> = {
  method: '选择方法',
  method_summary: '选择方法',
  strategy: '选择方法',
  dev_questions: 'dev 题目数',
  dev_n: 'dev 样本数',
  dev_positive: 'dev 正例数',
  dev_absent: 'dev 无答案数',
  positive_n: 'dev 正例数',
  absent_n: 'dev 无答案数',
  grid: '候选阈值',
  candidates: '候选阈值',
  selected: '选定阈值',
  thresholds: '选定阈值',
  frozen_at: '冻结时间',
  note: '说明',
  'thresholds.keyword': '阈值 · 关键词',
  'thresholds.asr': '阈值 · 仅语音',
  'thresholds.ocr': '阈值 · 仅画面',
  'thresholds.fusion': '阈值 · 语音+画面',
  n_dev: 'dev 题目数',
  n_positive: 'dev 正例数',
  n_absent: 'dev 无答案数',
  created_at: '校准时间',
  config_hash: '配置哈希',
}

interface KVPair {
  key: string
  label: string
  value: string
  showKey: boolean
}

function toPairs(raw: unknown, labels: Record<string, string> = {}): KVPair[] {
  const out: KVPair[] = []
  const visit = (value: unknown, keyPath: string[], depth: number): void => {
    if (value === null || value === undefined) return
    if (typeof value === 'object' && !Array.isArray(value) && depth < 4) {
      const entries = Object.entries(value as Record<string, unknown>)
      if (!entries.length) return
      for (const [key, child] of entries) visit(child, [...keyPath, key], depth + 1)
      return
    }
    const fullPath = keyPath.join('.')
    const last = keyPath[keyPath.length - 1] ?? 'value'
    let text: string
    if (Array.isArray(value)) {
      if (!value.length) return
      text = value.map((item) => compactValue(item, 70)).join(' / ')
    } else {
      text = compactValue(value, 190)
    }
    if (!text || text === '—') return
    const key = fullPath || 'value'
    const label = labels[fullPath] ?? labels[last] ?? last
    out.push({ key, label, value: text, showKey: !fullPath.includes('.') && label !== key })
  }
  if (raw === null || raw === undefined) return []
  if (typeof raw === 'string') {
    const text = raw.trim()
    return text ? [{ key: 'text', label: '说明', value: text, showKey: false }] : []
  }
  if (typeof raw !== 'object') {
    return [{ key: 'value', label: '值', value: compactValue(raw), showKey: false }]
  }
  visit(raw, [], 0)
  return out
}

const configPairs = computed(() =>
  toPairs(experiment.value?.config, CONFIG_LABELS)
    // 这些字段已在运行概览 / 阈值 / notes 中展示，配置卡里不重复罗列。
    .filter(
      (pair) =>
        !['run_id', 'created_at', 'split', 'notes'].includes(pair.key) &&
        !pair.key.startsWith('thresholds.'),
    ),
)
const calibrationPairs = computed(() => toPairs(experiment.value?.calibration, CALIBRATION_LABELS))
const summaryText = computed(() => {
  const raw = experiment.value?.summary
  return typeof raw === 'string' ? raw.trim() : ''
})
const summaryPairs = computed(() => {
  const raw = experiment.value?.summary
  return raw && typeof raw !== 'string' ? toPairs(raw) : []
})

/* ============================== 阈值 ============================== */

const thresholdByMode = computed(() => normalizeThresholds(experiment.value?.thresholds))
const thresholdEntries = computed(() =>
  MODE_ORDER.map((mode) => {
    const byMode = thresholdByMode.value
    const known = byMode !== null
    const value = byMode ? byMode[mode] : null
    return { mode, label: MODE_META[mode].label, known, value }
  }),
)
const thresholdsMissing = computed(() => thresholdByMode.value === null)
const uncalibratedModes = computed(() =>
  thresholdEntries.value
    .filter((item) => item.known && item.value === null)
    .map((item) => item.label),
)

/* ============================== 核心对照表 ============================== */

const metricIndex = computed<Record<string, Metric>>(() => {
  const map: Record<string, Metric> = {}
  for (const metric of metrics.value) {
    if (!metric || typeof metric !== 'object') continue
    if (typeof metric.mode !== 'string' || typeof metric.group !== 'string') continue
    map[`${metric.group}|${metric.mode}`] = metric
  }
  return map
})

const allRows = computed(() =>
  MODE_ORDER.map((mode) => ({
    mode,
    metric: metricIndex.value[`all|${mode}`] ?? null,
  })),
)
const hasAllMetrics = computed(() => allRows.value.some((row) => row.metric !== null))

function metricFor(group: string, mode: SearchMode): Metric | null {
  return metricIndex.value[`${group}|${mode}`] ?? null
}

function barWidth(value: number | null | undefined): string {
  return `${(clamp01(value) * 100).toFixed(2)}%`
}

/* ============================== 分题型矩阵 ============================== */

const matrixMetric = ref<'hit_at_1' | 'hit_at_3'>('hit_at_1')
const matrixMetricLabel = computed(() => (matrixMetric.value === 'hit_at_1' ? 'Hit@1' : 'Hit@3'))
const matrixHasAny = computed(() => metrics.value.some((metric) => metric && metric.group !== 'all'))

function matrixCellValue(type: QuestionType, mode: SearchMode): number | null {
  const metric = metricFor(type, mode)
  if (!metric) return null
  return type === 'absent' ? metric.false_accept : metric[matrixMetric.value]
}

function matrixCellN(type: QuestionType, mode: SearchMode): number | null {
  const metric = metricFor(type, mode)
  if (!metric) return null
  return type === 'absent' ? metric.n_absent : metric.n_positive
}

/* ============================== 逐题明细 ============================== */

const modeFilter = ref<'all' | SearchMode>('all')
const typeFilter = ref<string>('all')
const failuresOnly = ref(false)
const expandedKey = ref<string | null>(null)

const sortedTrials = computed(() => sortTrials(trials.value))

const failureCount = computed(() => trials.value.filter((trial) => trial.hit1 === false).length)

const modeCounts = computed<Record<string, number>>(() => {
  const counts: Record<string, number> = {}
  for (const trial of trials.value) {
    if (typeof trial.mode !== 'string') continue
    counts[trial.mode] = (counts[trial.mode] ?? 0) + 1
  }
  return counts
})

const typeOptions = computed(() => {
  const counts = new Map<string, number>()
  for (const trial of trials.value) {
    const type = trial.type
    if (typeof type === 'string' && type.trim() !== '') {
      counts.set(type, (counts.get(type) ?? 0) + 1)
    }
  }
  const order = new Map<string, number>(QUESTION_TYPE_ORDER.map((type, index) => [type, index]))
  return [...counts.entries()]
    .sort((a, b) => (order.get(a[0]) ?? 99) - (order.get(b[0]) ?? 99) || a[0].localeCompare(b[0]))
    .map(([value, count]) => ({ value, label: questionTypeLabel(value), count }))
})

const filteredTrials = computed(() =>
  sortedTrials.value.filter((trial) => {
    if (modeFilter.value !== 'all' && trial.mode !== modeFilter.value) return false
    if (typeFilter.value !== 'all' && trial.type !== typeFilter.value) return false
    if (failuresOnly.value && trial.hit1 !== false) return false
    return true
  }),
)

const filtersActive = computed(
  () => modeFilter.value !== 'all' || typeFilter.value !== 'all' || failuresOnly.value,
)

const hasErrorLatency = computed(() =>
  trials.value.some(
    (trial) =>
      Object.prototype.hasOwnProperty.call(trial, 'error_ms') ||
      Object.prototype.hasOwnProperty.call(trial, 'latency_ms'),
  ),
)
const trialColCount = computed(() => 10 + (hasErrorLatency.value ? 1 : 0))

watch([modeFilter, typeFilter, failuresOnly], () => {
  expandedKey.value = null
})

function resetFilters(): void {
  modeFilter.value = 'all'
  typeFilter.value = 'all'
  failuresOnly.value = false
}

function trialRowKey(trial: Trial): string {
  return [trial.question_id, trial.mode, trial.video_id, trial.rev].join('|')
}

function toggleRow(trial: Trial): void {
  const key = trialRowKey(trial)
  expandedKey.value = expandedKey.value === key ? null : key
}

function trialVideoLink(trial: Trial): string {
  const videoId = encodeURIComponent(String(trial.video_id ?? ''))
  const query = encodeURIComponent(String(trial.query ?? ''))
  const mode = trial.mode ? `&mode=${encodeURIComponent(trial.mode)}` : ''
  return `/watch/${videoId}?q=${query}${mode}`
}

function trialStatusMeta(status: string): { label: string; tone: string; icon: string } {
  if (status === 'ok') return { label: '充分', tone: 'ok', icon: 'shield-check' }
  if (status === 'weak') return { label: '弱证据', tone: 'warn', icon: 'alert-circle' }
  if (status === 'empty') return { label: '无结果', tone: 'neutral', icon: 'search-x' }
  return { label: status || '未知', tone: 'neutral', icon: 'info' }
}

function intervalsOf(trial: Trial): Array<[number, number]> {
  const raw = trial.intervals_ms
  if (!Array.isArray(raw)) return []
  const out: Array<[number, number]> = []
  for (const interval of raw) {
    if (Array.isArray(interval) && interval.length >= 2) {
      const start = firstFiniteNumber(interval[0])
      const end = firstFiniteNumber(interval[1])
      if (start !== null && end !== null) out.push([start, end])
    }
  }
  return out
}

interface NormalizedTrialHit {
  anchorMs: number | null
  seekMs: number | null
  source: string
  score: number | null
  primaryText: string
  windowId: string
  frameId: string | null
  unitId: string
}

function normalizeTrialHits(trial: Trial): NormalizedTrialHit[] {
  const list = trial.hits
  if (!Array.isArray(list)) return []
  const out: NormalizedTrialHit[] = []
  for (const item of list) {
    if (!item || typeof item !== 'object') continue
    const record = item as Record<string, unknown>
    const source = typeof record.source === 'string' ? record.source : ''
    const asr = pickText(record.asr_text)
    const ocr = pickText(record.ocr_text)
    const primary = source === 'asr' ? asr || ocr : ocr || asr
    const scores =
      record.scores && typeof record.scores === 'object'
        ? (record.scores as Record<string, unknown>)
        : null
    out.push({
      anchorMs: firstFiniteNumber(record.anchor_ms, record.start_ms),
      seekMs: firstFiniteNumber(record.seek_ms),
      source,
      score: firstFiniteNumber(record.score, record.final, scores?.final),
      primaryText: primary || '（无文本）',
      windowId: typeof record.window_id === 'string' ? record.window_id : '—',
      frameId: typeof record.frame_id === 'string' ? record.frame_id : null,
      unitId: typeof record.unit_id === 'string' ? record.unit_id : '—',
    })
  }
  return out
}

const KNOWN_TRIAL_KEYS = new Set([
  'question_id',
  'query',
  'video_id',
  'rev',
  'mode',
  'hit1',
  'hit3',
  'top_anchor_ms',
  'status',
  'type',
  'intervals_ms',
  'error_ms',
  'latency_ms',
  'video_alias',
  'hits',
])

function extraFields(trial: Trial): Array<{ key: string; value: string }> {
  const out: Array<{ key: string; value: string }> = []
  for (const [key, value] of Object.entries(trial)) {
    if (KNOWN_TRIAL_KEYS.has(key)) continue
    if (value === null || value === undefined) continue
    if (typeof value === 'string' && value.trim() === '') continue
    if (Array.isArray(value) && value.length === 0) continue
    out.push({ key, value: compactValue(value, 110) })
  }
  return out
}

function hasIntervalsField(trial: Trial): boolean {
  return trial.intervals_ms !== undefined && trial.intervals_ms !== null
}

function hasTrialDetails(trial: Trial): boolean {
  return (
    hasIntervalsField(trial) ||
    normalizeTrialHits(trial).length > 0 ||
    extraFields(trial).length > 0
  )
}

/* ============================== 生命周期 ============================== */

onMounted(() => {
  void load()
})

onBeforeUnmount(() => {
  disposed = true
  if (copyTimer !== null) {
    window.clearTimeout(copyTimer)
    copyTimer = null
  }
})
</script>

<template>
  <div class="page-shell exp-page">
    <!-- 页头 -->
    <header class="exp-head">
      <div class="exp-head-copy">
        <h1>实验报告</h1>
        <p class="exp-lead">
          在开发集上调好证据阈值，冻结后在测试集上只报告一次。下面的数字全部来自本次运行，可以逐题复算。
        </p>
      </div>
      <div class="exp-head-actions">
        <button
          type="button"
          class="btn btn-secondary btn-sm"
          :disabled="loading || refreshing"
          title="重新读取 GET /api/experiments/latest"
          @click="load(true)"
        >
          <Icon name="refresh" :size="14" :class="{ 'is-spinning': refreshing }" />
          {{ refreshing ? '刷新中…' : '刷新' }}
        </button>
      </div>
    </header>

    <div v-if="refreshError" class="banner banner-warn refresh-banner" role="status">
      <Icon name="alert-circle" :size="16" />
      <div class="banner-body">
        <p class="banner-title">刷新失败，当前展示上次成功加载的数据</p>
        <p>{{ refreshError }}</p>
      </div>
      <button type="button" class="banner-close" aria-label="关闭提示" @click="refreshError = ''">
        <Icon name="x" :size="15" />
      </button>
    </div>

    <!-- 加载骨架 -->
    <div v-if="loading && !experiment" class="exp-skeleton" aria-busy="true">
      <span class="sr-only" role="status">正在加载实验数据…</span>
      <div class="skeleton" style="height: 112px; border-radius: 20px"></div>
      <div class="skeleton" style="height: 296px; border-radius: 20px; margin-top: 16px"></div>
      <div class="skeleton" style="height: 236px; border-radius: 20px; margin-top: 16px"></div>
    </div>

    <!-- 加载失败 -->
    <section v-else-if="loadError && !experiment" class="exp-state card">
      <span class="exp-state-icon exp-state-icon--danger">
        <Icon name="alert-triangle" :size="28" />
      </span>
      <p class="eyebrow eyebrow--evidence">实验数据读取失败</p>
      <h2>暂时拿不到实验报告</h2>
      <p class="exp-state-msg">{{ loadError.message }}</p>
      <span class="code-chip">{{ loadError.code }}</span>
      <div class="exp-state-actions">
        <button type="button" class="btn btn-primary" :disabled="loading" @click="reload">
          <span v-if="loading" class="spinner" aria-hidden="true"></span>
          <Icon v-else name="refresh" :size="16" />
          重新加载
        </button>
        <router-link to="/" class="btn btn-secondary">
          <Icon name="film" :size="16" />返回视频库
        </router-link>
      </div>
      <p class="exp-state-hint">
        请确认 TimeSeek 后端已在 <span class="mono">127.0.0.1:8000</span> 运行，且实验脚本至少运行过一次。
      </p>
    </section>

    <!-- 空状态 -->
    <section v-else-if="experiment && isEmpty" class="exp-empty card">
      <div class="exp-empty-art" aria-hidden="true">
        <span class="exp-empty-back"></span>
        <span class="exp-empty-main"><Icon name="flask" :size="36" /></span>
        <span class="exp-empty-float"><Icon name="chart" :size="17" /></span>
      </div>
      <p class="eyebrow">等待第一次评测</p>
      <h2>尚未运行实验</h2>
      <p class="exp-empty-lead">
        还没有可展示的实验结果。先在 <b>dev 开发集</b>上为四种模式选择证据阈值，再冻结阈值在
        <b>test 测试集</b>上评测；两步都会把结果写入服务端，接口就绪后本页会自动展示对照表与逐题明细。
      </p>

      <div class="cmd-grid">
        <div class="cmd-card">
          <div class="cmd-head">
            <span class="cmd-step">1</span>
            <div>
              <p class="cmd-title">开发集校准（选择阈值）</p>
              <p class="cmd-sub">在 dev 上评估候选阈值，按正例命中与负例拒答的均衡表现选定各模式阈值。</p>
            </div>
          </div>
          <div class="cmd-code">
            <code><span class="prompt">$</span>{{ CALIBRATE_CMD }}</code>
            <button
              type="button"
              class="copy-btn"
              :class="{ 'is-copied': copiedKey === 'calibrate' }"
              :aria-label="copiedKey === 'calibrate' ? '已复制开发集校准命令' : '复制开发集校准命令'"
              @click="copyText('calibrate', CALIBRATE_CMD)"
            >
              <Icon :name="copiedKey === 'calibrate' ? 'check' : 'copy'" :size="12" />
              {{ copiedKey === 'calibrate' ? '已复制' : '复制' }}
            </button>
          </div>
        </div>
        <div class="cmd-card">
          <div class="cmd-head">
            <span class="cmd-step">2</span>
            <div>
              <p class="cmd-title">测试集冻结评测（只报告）</p>
              <p class="cmd-sub">使用校准阶段冻结的阈值在 test 上评测，不再调参；四模式共用同一批视频、窗口与去重规则。</p>
            </div>
          </div>
          <div class="cmd-code">
            <code><span class="prompt">$</span>{{ TEST_CMD }}</code>
            <button
              type="button"
              class="copy-btn"
              :class="{ 'is-copied': copiedKey === 'test' }"
              :aria-label="copiedKey === 'test' ? '已复制测试集评测命令' : '复制测试集评测命令'"
              @click="copyText('test', TEST_CMD)"
            >
              <Icon :name="copiedKey === 'test' ? 'check' : 'copy'" :size="12" />
              {{ copiedKey === 'test' ? '已复制' : '复制' }}
            </button>
          </div>
        </div>
      </div>

      <p class="exp-empty-next">
        <Icon name="info" :size="14" />
        <span>在项目根目录执行上述命令；完成后点击右上角「刷新数据」，即可在这里看到真实指标与逐题错误样例。</span>
      </p>
    </section>

    <!-- 就绪报告 -->
    <template v-else-if="experiment">
      <!-- 运行概览 -->
      <section class="run-card card" aria-labelledby="run-title">
        <div class="run-top">
          <div class="run-title-wrap">
            <span class="run-status">
              <span class="run-status-dot" aria-hidden="true"></span>
              {{ isReady ? '已就绪' : '状态未知' }}
            </span>
            <h2 id="run-title">
              运行
              <span class="mono run-id">{{ runId || '未提供 run_id' }}</span>
            </h2>
          </div>
          <div class="run-meta">
            <span class="run-meta-item"><Icon name="clock" :size="13" />生成于 {{ fmtDateTime(createdAt) }}</span>
            <span v-if="split" class="run-meta-item">
              {{ split === 'test' ? '测试集' : split === 'dev' ? '开发集' : split }}
            </span>
            <button
              type="button"
              class="copy-mini"
              :class="{ 'is-copied': copiedKey === 'run' }"
              :disabled="!runId"
              :aria-label="copiedKey === 'run' ? '已复制 run_id' : '复制 run_id'"
              @click="copyText('run', runId || '')"
            >
              <Icon :name="copiedKey === 'run' ? 'check' : 'copy'" :size="13" />
              {{ copiedKey === 'run' ? '已复制' : '复制 run_id' }}
            </button>
          </div>
        </div>

        <div class="threshold-row">
          <span class="threshold-title">证据阈值</span>
          <div class="threshold-chips">
            <span
              v-for="item in thresholdEntries"
              :key="item.mode"
              class="threshold-chip"
              :class="{ 'is-null': item.value === null }"
            >
              <span class="threshold-mode">{{ item.label }}</span>
              <span v-if="item.value !== null" class="threshold-value num">{{ fmtScore(item.value) }}</span>
              <span v-else-if="item.known" class="threshold-value threshold-value--null">未校准</span>
              <span v-else class="threshold-value threshold-value--null">未提供</span>
            </span>
          </div>
        </div>
        <p v-if="uncalibratedModes.length" class="threshold-warning">
          <Icon name="alert-circle" :size="14" />
          <span>
            未校准：{{ uncalibratedModes.join('、') }}。未校准模式的非空结果会以弱证据展示，仅供浏览与核对，不能当作确定答案。
          </span>
        </p>
        <p v-else-if="thresholdsMissing" class="threshold-note">
          <Icon name="info" :size="14" />
          <span>接口未提供 thresholds 阈值信息；无法从本页判断各模式是否已校准。</span>
        </p>

        <ul v-if="notes.length" class="run-notes">
          <li v-for="(note, index) in notes" :key="index">
            <Icon name="info" :size="13" />
            <span>{{ note }}</span>
          </li>
        </ul>
      </section>

      <!-- 01 核心对照 -->
      <section class="report-section" aria-labelledby="core-title">
        <div class="section-head">
          <div>
            <h2 id="core-title">四种模式，整体表现</h2>
          </div>
        </div>
        <div class="report-card card">
          <p class="report-caption">
            主表：行 = 模式（keyword / asr / ocr / fusion）。Hit@1、Hit@3 只统计正例；无答案误报率只统计无答案题；正例拒答率为正例中返回
            weak / empty 的比例。空分母显示「—」，样本数均来自本次运行。
          </p>
          <div v-if="!hasAllMetrics" class="table-alert">
            <Icon name="info" :size="14" />
            <span>
              接口返回的 metrics {{ metrics.length ? '中没有 group=all 的汇总行' : '为空' }}，下表指标均以 — 占位，不代表 0。
            </span>
          </div>
          <div class="table-scroll">
            <table class="data-table metrics-table">
              <caption class="sr-only">
                四种模式在全部题目上的核心指标（group = all）
              </caption>
              <thead>
                <tr>
                  <th scope="col">模式</th>
                  <th scope="col">Hit@1</th>
                  <th scope="col">Hit@3</th>
                  <th scope="col">无答案误报率</th>
                  <th scope="col">正例拒答率</th>
                  <th scope="col">定位误差中位</th>
                  <th scope="col">延迟 中位 / P95</th>
                  <th scope="col">样本（正例 / 无答案）</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in allRows" :key="row.mode" :class="`mode-row mode-${row.mode}`">
                  <th scope="row" class="mode-cell">
                    <span class="mode-tag">
                      <span class="mode-dot" aria-hidden="true"></span>
                      {{ MODE_META[row.mode].label }}
                      <span class="mono mode-code">{{ row.mode }}</span>
                    </span>
                    <span class="mode-sub">{{ MODE_META[row.mode].tableDesc }}</span>
                  </th>
                  <template v-if="row.metric">
                    <td>
                      <div class="ratio-cell">
                        <span class="ratio-value num">{{ fmtPercent(row.metric.hit_at_1) }}</span>
                        <span v-if="row.metric.hit_at_1 !== null" class="bar" aria-hidden="true">
                          <span class="bar-fill" :style="{ width: barWidth(row.metric.hit_at_1) }"></span>
                        </span>
                        <span class="cell-sub">正例 n={{ row.metric.n_positive }}</span>
                      </div>
                    </td>
                    <td>
                      <div class="ratio-cell">
                        <span class="ratio-value num">{{ fmtPercent(row.metric.hit_at_3) }}</span>
                        <span v-if="row.metric.hit_at_3 !== null" class="bar" aria-hidden="true">
                          <span class="bar-fill" :style="{ width: barWidth(row.metric.hit_at_3) }"></span>
                        </span>
                        <span class="cell-sub">正例 n={{ row.metric.n_positive }}</span>
                      </div>
                    </td>
                    <td>
                      <div class="ratio-cell">
                        <span class="ratio-value num">{{ fmtPercent(row.metric.false_accept) }}</span>
                        <span v-if="row.metric.false_accept !== null" class="bar" aria-hidden="true">
                          <span
                            class="bar-fill is-negative"
                            :style="{ width: barWidth(row.metric.false_accept) }"
                          ></span>
                        </span>
                        <span class="cell-sub">无答案 n={{ row.metric.n_absent }}</span>
                      </div>
                    </td>
                    <td>
                      <div class="ratio-cell">
                        <span class="ratio-value num">{{ fmtPercent(row.metric.positive_reject) }}</span>
                        <span v-if="row.metric.positive_reject !== null" class="bar" aria-hidden="true">
                          <span
                            class="bar-fill is-negative"
                            :style="{ width: barWidth(row.metric.positive_reject) }"
                          ></span>
                        </span>
                        <span class="cell-sub">正例 n={{ row.metric.n_positive }}</span>
                      </div>
                    </td>
                    <td>
                      <div class="ms-cell">
                        <span class="ms-value num">{{ fmtMs(row.metric.median_error_ms) }}</span>
                        <span v-if="row.metric.missing > 0" class="cell-sub cell-sub--warn">
                          缺锚点 {{ row.metric.missing }} 题
                        </span>
                        <span v-else class="cell-sub">仅统计有返回的正例</span>
                      </div>
                    </td>
                    <td>
                      <div class="ms-cell">
                        <span class="ms-value num">{{ fmtMs(row.metric.median_ms) }}</span>
                        <span class="ms-p95 num"> / {{ fmtMs(row.metric.p95_ms) }}</span>
                      </div>
                    </td>
                    <td>
                      <div class="sample-cell">
                        <span><b class="num">{{ row.metric.n_positive }}</b> 正例</span>
                        <span><b class="num">{{ row.metric.n_absent }}</b> 无答案</span>
                        <span v-if="row.metric.missing > 0" class="cell-sub cell-sub--warn">
                          缺锚点 {{ row.metric.missing }}
                        </span>
                      </div>
                    </td>
                  </template>
                  <td v-else :colspan="7" class="empty-metric-cell">
                    接口未返回该模式的 group=all 指标（不补造数据）
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="report-foot">
            <Icon name="info" :size="13" />
            <span>
              Hit@1 / Hit@3 与正例拒答率的分母为正例数（n_positive）；无答案误报率的分母为无答案题数（n_absent）；延迟为服务端检索耗时。
            </span>
          </div>
        </div>
      </section>

      <!-- 02 分题型 -->
      <section class="report-section" aria-labelledby="matrix-title">
        <div class="section-head">
          <div>
            <h2 id="matrix-title">分题型看：画面到底有没有用</h2>
          </div>
          <div class="matrix-toggle" role="group" aria-label="切换正例题型的命中指标">
            <button
              type="button"
              class="toggle-btn"
              :class="{ 'is-active': matrixMetric === 'hit_at_1' }"
              :aria-pressed="matrixMetric === 'hit_at_1'"
              @click="matrixMetric = 'hit_at_1'"
            >
              Hit@1
            </button>
            <button
              type="button"
              class="toggle-btn"
              :class="{ 'is-active': matrixMetric === 'hit_at_3' }"
              :aria-pressed="matrixMetric === 'hit_at_3'"
              @click="matrixMetric = 'hit_at_3'"
            >
              Hit@3
            </button>
          </div>
        </div>
        <div class="report-card card">
          <p class="report-caption">
            前四列为 <b>{{ matrixMetricLabel }}</b>（分母 = 该题型正例数，单元格下方标注 n）；最后一列「无答案」始终展示<b>无答案误报率</b>（分母
            = 该题型无答案数，越低越好）。空分母或未返回显示「—」。
          </p>
          <div v-if="!matrixHasAny" class="table-alert">
            <Icon name="info" :size="14" />
            <span>接口返回的 metrics 中没有 group≠all 的分题型行；下表仅展示占位「—」，不补造数据。</span>
          </div>
          <div class="table-scroll">
            <table class="data-table matrix-table">
              <caption class="sr-only">
                各模式在各题型上的命中率矩阵
              </caption>
              <thead>
                <tr>
                  <th scope="col">模式</th>
                  <th v-for="type in QUESTION_TYPE_ORDER" :key="type" scope="col">
                    <span class="th-main">{{ questionTypeLabel(type) }}</span>
                    <span v-if="type === 'absent'" class="th-sub">误报率</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="mode in MODE_ORDER" :key="mode" :class="`mode-row mode-${mode}`">
                  <th scope="row" class="mode-cell mode-cell--compact">
                    <span class="mode-tag">
                      <span class="mode-dot" aria-hidden="true"></span>
                      {{ MODE_META[mode].label }}
                      <span class="mono mode-code">{{ mode }}</span>
                    </span>
                  </th>
                  <td v-for="type in QUESTION_TYPE_ORDER" :key="type" class="matrix-cell">
                    <div v-if="matrixCellValue(type, mode) !== null" class="ratio-cell">
                      <span class="ratio-value num">{{ fmtPercent(matrixCellValue(type, mode)) }}</span>
                      <span class="bar" aria-hidden="true">
                        <span
                          class="bar-fill"
                          :class="{ 'is-negative': type === 'absent' }"
                          :style="{ width: barWidth(matrixCellValue(type, mode)) }"
                        ></span>
                      </span>
                      <span class="cell-sub">n={{ matrixCellN(type, mode) }}</span>
                    </div>
                    <div v-else class="ratio-cell is-empty">
                      <span class="ratio-value">—</span>
                      <span v-if="matrixCellN(type, mode) !== null" class="cell-sub">
                        n={{ matrixCellN(type, mode) }}
                      </span>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="report-foot">
            <Icon name="info" :size="13" />
            <span>
              「仅画面」题只在课件画面中出现关键词；融合模式在单通道缺失时取另一路原分。小样本下单个题目即可让比例明显变化，请结合逐题明细阅读。
            </span>
          </div>
        </div>
      </section>

      <!-- 03 逐题明细 -->
      <section class="report-section" aria-labelledby="trials-title">
        <div class="section-head">
          <div>
            <h2 id="trials-title">逐题明细</h2>
          </div>
        </div>
        <div class="report-card card">
          <div v-if="!trials.length" class="trials-empty">
            <Icon name="list" :size="22" />
            <p>本次运行没有返回逐题明细（trials 为空）。</p>
          </div>
          <template v-else>
            <p class="report-caption">
              按题号自然序、同题四模式相邻排列；点击「查看视频」会打开对应视频并把本题 query 与模式带入工作台。
              <b>Hit@1 = ✗</b> 的失败样例以红色行与「✗ 未命中」醒目标记，不删除失败题。
            </p>

            <div class="trials-toolbar">
              <div class="filter-row">
                <span class="filter-label">模式</span>
                <div class="filter-chips" role="group" aria-label="按模式筛选逐题明细">
                  <button
                    type="button"
                    class="filter-chip"
                    :class="{ 'is-active': modeFilter === 'all' }"
                    :aria-pressed="modeFilter === 'all'"
                    @click="modeFilter = 'all'"
                  >
                    全部
                    <span class="filter-count">{{ trials.length }}</span>
                  </button>
                  <button
                    v-for="mode in MODE_ORDER"
                    :key="mode"
                    type="button"
                    class="filter-chip"
                    :class="[`chip-${mode}`, { 'is-active': modeFilter === mode }]"
                    :aria-pressed="modeFilter === mode"
                    @click="modeFilter = mode"
                  >
                    <span class="filter-dot" aria-hidden="true"></span>
                    {{ MODE_META[mode].label }}
                    <span class="mono filter-code">{{ mode }}</span>
                    <span class="filter-count">{{ modeCounts[mode] ?? 0 }}</span>
                  </button>
                </div>
              </div>
              <div class="filter-row filter-row--sub">
                <label v-if="typeOptions.length" class="filter-select-wrap" for="trial-type-filter">
                  <span class="filter-label">题型</span>
                  <select id="trial-type-filter" v-model="typeFilter" class="filter-select">
                    <option value="all">全部题型</option>
                    <option v-for="option in typeOptions" :key="option.value" :value="option.value">
                      {{ option.label }}（{{ option.count }}）
                    </option>
                  </select>
                </label>
                <button
                  type="button"
                  class="filter-chip filter-chip--fail"
                  :class="{ 'is-active': failuresOnly }"
                  :aria-pressed="failuresOnly"
                  @click="failuresOnly = !failuresOnly"
                >
                  <Icon name="alert-triangle" :size="13" />
                  只看失败样例
                  <span class="filter-count">{{ failureCount }}</span>
                </button>
                <span class="filter-result">
                  显示 <b>{{ filteredTrials.length }}</b> / {{ trials.length }} 题
                </span>
                <button
                  v-if="filtersActive"
                  type="button"
                  class="filter-reset"
                  @click="resetFilters"
                >
                  <Icon name="x" :size="12" />清除筛选
                </button>
              </div>
            </div>

            <div v-if="!filteredTrials.length" class="trials-empty">
              <Icon name="search-x" :size="22" />
              <p>当前筛选条件下没有题目。</p>
              <button type="button" class="btn btn-secondary btn-sm" @click="resetFilters">
                清除筛选
              </button>
            </div>

            <div v-else class="trials-scroll">
              <table class="data-table trials-table">
                <caption class="sr-only">
                  逐题明细：可按模式与题型筛选，展开查看标注区间与返回的 hits
                </caption>
                <thead>
                  <tr>
                    <th scope="col">题号</th>
                    <th scope="col">题型</th>
                    <th scope="col">问题</th>
                    <th scope="col">模式</th>
                    <th scope="col">Hit@1</th>
                    <th scope="col">Hit@3</th>
                    <th scope="col">定位</th>
                    <th scope="col">状态</th>
                    <th v-if="hasErrorLatency" scope="col">错误 / 延迟</th>
                    <th scope="col">查看视频</th>
                    <th scope="col">详情</th>
                  </tr>
                </thead>
                <tbody>
                  <template v-for="trial in filteredTrials" :key="trialRowKey(trial)">
                    <tr
                      class="trial-row"
                      :class="{
                        'is-failure': trial.hit1 === false,
                        'is-expanded': expandedKey === trialRowKey(trial),
                      }"
                    >
                      <td class="trial-id">
                        <span class="mono question-id">{{ trial.question_id }}</span>
                      </td>
                      <td>
                        <span class="type-tag" :class="{ 'is-absent': trial.type === 'absent' }">
                          {{ questionTypeLabel(trial.type) }}
                        </span>
                      </td>
                      <td class="trial-query-cell">
                        <p class="trial-query" :title="trial.query">{{ trial.query }}</p>
                        <span v-if="trial.video_alias" class="trial-alias">
                          <Icon name="film" :size="11" />{{ trial.video_alias }}
                        </span>
                      </td>
                      <td>
                        <span class="mode-tag mode-tag--small">
                          <span class="mode-dot" aria-hidden="true"></span>
                          {{ MODE_META[trial.mode]?.label ?? trial.mode }}
                          <span class="mono mode-code">{{ trial.mode }}</span>
                        </span>
                      </td>
                      <td>
                        <span v-if="trial.hit1 === true" class="hit hit--yes">
                          <span class="hit-mark" aria-hidden="true">✓</span>命中
                        </span>
                        <span v-else-if="trial.hit1 === false" class="hit hit--no">
                          <span class="hit-mark" aria-hidden="true">✗</span>未命中
                        </span>
                        <span v-else class="hit hit--null" title="该题不适用或未计算">—</span>
                      </td>
                      <td>
                        <span v-if="trial.hit3 === true" class="hit hit--yes">
                          <span class="hit-mark" aria-hidden="true">✓</span>命中
                        </span>
                        <span v-else-if="trial.hit3 === false" class="hit hit--no">
                          <span class="hit-mark" aria-hidden="true">✗</span>未命中
                        </span>
                        <span v-else class="hit hit--null" title="该题不适用或未计算">—</span>
                      </td>
                      <td>
                        <span
                          v-if="trial.top_anchor_ms !== null && trial.top_anchor_ms !== undefined"
                          class="anchor-time num"
                          :title="`${trial.top_anchor_ms} ms`"
                        >
                          {{ fmtTimePrecise(trial.top_anchor_ms) }}
                        </span>
                        <span v-else class="muted">—</span>
                      </td>
                      <td>
                        <span
                          class="badge trial-status"
                          :class="`badge-${trialStatusMeta(trial.status).tone}`"
                        >
                          <Icon :name="trialStatusMeta(trial.status).icon" :size="12" />
                          {{ trialStatusMeta(trial.status).label }}
                          <span class="mono status-code">{{ trial.status }}</span>
                        </span>
                      </td>
                      <td v-if="hasErrorLatency" class="trial-error-cell">
                        <template
                          v-if="
                            (trial.error_ms !== null && trial.error_ms !== undefined) ||
                            (trial.latency_ms !== null && trial.latency_ms !== undefined)
                          "
                        >
                          <span
                            v-if="trial.error_ms !== null && trial.error_ms !== undefined"
                            class="err-line"
                          >
                            <span class="err-key">误差</span>
                            <span class="num">{{ fmtMs(trial.error_ms) }}</span>
                          </span>
                          <span
                            v-if="trial.latency_ms !== null && trial.latency_ms !== undefined"
                            class="err-line"
                          >
                            <span class="err-key">延迟</span>
                            <span class="num">{{ fmtMs(trial.latency_ms) }}</span>
                          </span>
                        </template>
                        <span v-else class="muted">—</span>
                      </td>
                      <td>
                        <router-link
                          :to="trialVideoLink(trial)"
                          class="trial-link"
                          :title="`打开视频并带入本题 query：${trial.query}`"
                        >
                          查看视频
                          <Icon name="arrow-up-right" :size="12" />
                        </router-link>
                      </td>
                      <td class="expand-cell">
                        <button
                          v-if="hasTrialDetails(trial)"
                          type="button"
                          class="row-expand"
                          :aria-expanded="expandedKey === trialRowKey(trial)"
                          :aria-label="`${expandedKey === trialRowKey(trial) ? '收起' : '展开'} ${trial.question_id} ${MODE_META[trial.mode]?.label ?? trial.mode} 的标注区间与命中详情`"
                          @click="toggleRow(trial)"
                        >
                          <Icon
                            name="chevron-down"
                            :size="16"
                            class="row-caret"
                            :class="{ open: expandedKey === trialRowKey(trial) }"
                          />
                        </button>
                        <span v-else class="muted">—</span>
                      </td>
                    </tr>
                    <tr v-if="expandedKey === trialRowKey(trial)" class="trial-detail-row">
                      <td :colspan="trialColCount">
                        <div class="trial-detail">
                          <div v-if="hasIntervalsField(trial)" class="td-section">
                            <p class="td-title">
                              <Icon name="target" :size="14" />
                              标注区间 <span class="mono">intervals_ms</span>
                            </p>
                            <div v-if="intervalsOf(trial).length" class="interval-list">
                              <span
                                v-for="(interval, intervalIndex) in intervalsOf(trial)"
                                :key="intervalIndex"
                                class="interval-chip"
                              >
                                <span class="num">
                                  {{ fmtTimePrecise(interval[0]) }} – {{ fmtTimePrecise(interval[1]) }}
                                </span>
                                <span class="mono interval-raw">
                                  {{ interval[0] }}–{{ interval[1] }} ms
                                </span>
                              </span>
                            </div>
                            <p v-else class="td-empty">
                              {{
                                trial.type === 'absent'
                                  ? '无答案题：没有人工标注区间（intervals_ms = []）。'
                                  : '本题没有标注区间数据。'
                              }}
                            </p>
                          </div>

                          <div v-if="normalizeTrialHits(trial).length" class="td-section">
                            <p class="td-title">
                              <Icon name="list" :size="14" />
                              返回命中 <span class="mono">hits</span>（{{ normalizeTrialHits(trial).length }} 条）
                            </p>
                            <ol class="td-hits">
                              <li
                                v-for="(hit, hitIndex) in normalizeTrialHits(trial)"
                                :key="hitIndex"
                                class="td-hit"
                              >
                                <span class="td-hit-rank num">#{{ hitIndex + 1 }}</span>
                                <span
                                  class="badge"
                                  :class="
                                    hit.source === 'asr'
                                      ? 'badge-speech'
                                      : hit.source === 'ocr'
                                        ? 'badge-evidence'
                                        : 'badge-neutral'
                                  "
                                >
                                  <Icon
                                    :name="
                                      hit.source === 'asr'
                                        ? 'volume'
                                        : hit.source === 'ocr'
                                          ? 'screen'
                                          : 'info'
                                    "
                                    :size="12"
                                  />
                                  {{
                                    hit.source === 'asr'
                                      ? '语音'
                                      : hit.source === 'ocr'
                                        ? '画面'
                                        : hit.source || '未知'
                                  }}
                                </span>
                                <span class="td-hit-time num">
                                  {{ hit.anchorMs !== null ? fmtTimePrecise(hit.anchorMs) : '—' }}
                                </span>
                                <span class="td-hit-text">{{ hit.source === 'ocr' ? tidyOcrText(hit.primaryText) : hit.primaryText }}</span>
                                <span class="td-hit-score num">score {{ fmtScore(hit.score) }}</span>
                              </li>
                            </ol>
                          </div>

                          <div
                            v-if="
                              (trial.error_ms !== null && trial.error_ms !== undefined) ||
                              (trial.latency_ms !== null && trial.latency_ms !== undefined) ||
                              trial.video_alias ||
                              extraFields(trial).length
                            "
                            class="td-meta"
                          >
                            <span
                              v-if="trial.error_ms !== null && trial.error_ms !== undefined"
                              class="td-meta-item"
                            >
                              <span class="mono">error_ms</span> {{ fmtMs(trial.error_ms) }}
                            </span>
                            <span
                              v-if="trial.latency_ms !== null && trial.latency_ms !== undefined"
                              class="td-meta-item"
                            >
                              <span class="mono">latency_ms</span> {{ fmtMs(trial.latency_ms) }}
                            </span>
                            <span v-if="trial.video_alias" class="td-meta-item">
                              <span class="mono">video_alias</span> {{ trial.video_alias }}
                            </span>
                            <span
                              v-for="extra in extraFields(trial)"
                              :key="extra.key"
                              class="td-meta-item"
                            >
                              <span class="mono">{{ extra.key }}</span> {{ extra.value }}
                            </span>
                          </div>
                        </div>
                      </td>
                    </tr>
                  </template>
                </tbody>
              </table>
            </div>

            <div class="report-foot">
              <Icon name="info" :size="13" />
              <span>
                共 {{ trials.length }} 行 · 按题号 → 模式排序 · 表格可横向 / 纵向滚动；点行尾箭头展开标注区间、hits 与扩展字段。失败题（Hit@1=false）不删除。
              </span>
            </div>
          </template>
        </div>
      </section>

      <!-- 可选扩展：配置与校准（放在逐题明细之后，让首屏优先展示核心对照表） -->
      <div
        v-if="configPairs.length || calibrationPairs.length || summaryText || summaryPairs.length"
        class="run-extra-grid run-extra-grid--tail"
      >
        <details v-if="configPairs.length" class="run-extra card-flat">
          <summary class="extra-summary">
            <span class="extra-title">配置快照</span>
            <span class="extra-count">{{ configPairs.length }} 项</span>
          </summary>
          <dl class="kv-grid">
            <div v-for="pair in configPairs" :key="pair.key" class="kv-item">
              <dt>{{ pair.label }}<span v-if="pair.showKey" class="mono kv-key">{{ pair.key }}</span></dt>
              <dd>{{ pair.value }}</dd>
            </div>
          </dl>
        </details>
        <details v-if="calibrationPairs.length" class="run-extra card-flat">
          <summary class="extra-summary">
            <span class="extra-title">校准记录</span>
            <span class="extra-count">{{ calibrationPairs.length }} 项</span>
          </summary>
          <dl class="kv-grid">
            <div v-for="pair in calibrationPairs" :key="pair.key" class="kv-item">
              <dt>{{ pair.label }}<span v-if="pair.showKey" class="mono kv-key">{{ pair.key }}</span></dt>
              <dd>{{ pair.value }}</dd>
            </div>
          </dl>
        </details>
        <details v-if="summaryText || summaryPairs.length" class="run-extra card-flat">
          <summary class="extra-summary">
            <span class="extra-title">运行摘要</span>
            <span class="extra-count">{{ summaryPairs.length }} 项</span>
          </summary>
          <p v-if="summaryText" class="summary-text">{{ summaryText }}</p>
          <dl v-else class="kv-grid">
            <div v-for="pair in summaryPairs" :key="pair.key" class="kv-item">
              <dt>{{ pair.label }}</dt>
              <dd>{{ pair.value }}</dd>
            </div>
          </dl>
        </details>
      </div>

      <!-- 口径 -->
      <section class="defs-card card-flat" aria-labelledby="defs-title">
        <div class="defs-head">
          <Icon name="info" :size="16" />
          <h3 id="defs-title">指标说明</h3>
        </div>
        <ul class="defs-list">
          <li>
            <b>Hit@1 / Hit@3</b>：首个（或前 3 个）证据锚点落入任一人工标注区间即命中；分母为对应题型的正例数，空结果计未命中。
          </li>
          <li>
            <b>无答案误报率</b>：无答案题中系统返回 <span class="mono">ok</span> 的比例，越低越好；<b>正例拒答率</b>：正例中返回
            <span class="mono">weak</span> 或 <span class="mono">empty</span> 的比例。
          </li>
          <li>
            <b>首条定位误差中位数</b>：首条锚点到最近标注区间的距离（区间内记 0），仅在返回了锚点的正例上统计；空结果记为缺锚点。
          </li>
          <li>
            <b>延迟</b>：服务端检索耗时（毫秒）；中位数与 P95 均来自本次运行的真实 trials。首次模型加载与解析总时长不包含在此列。
          </li>
          <li>
            阈值在 dev 上校准后冻结，test 只用于报告；样本量有限，比例仅作趋势参考，不夸大提升幅度，也不预设融合一定更好。
          </li>
        </ul>
      </section>
    </template>
  </div>
</template>

<style scoped>
.exp-page {
  max-width: 1400px;
}

/* ---------- 页头 ---------- */

.exp-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  padding: 12px 4px 18px;
}

.exp-head-copy {
  min-width: 0;
}

.exp-head h1 {
  font-size: clamp(30px, 3.1vw, 42px);
  font-weight: 800;
  line-height: 1.16;
  letter-spacing: -0.03em;
}

.exp-lead {
  max-width: 820px;
  margin-top: 11px;
  color: var(--muted);
  font-size: 14.5px;
  line-height: 1.78;
}

.exp-head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: none;
  padding-bottom: 3px;
}

.exp-flow {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 13px;
}

.flow-step {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px 4px 6px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 600;
  white-space: nowrap;
}

.flow-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--surface-3);
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 9.5px;
  font-weight: 700;
}

.flow-step--current {
  border-color: var(--primary-border);
  background: var(--primary-soft);
  color: var(--primary-strong);
}

.flow-step--current .flow-num {
  background: var(--primary);
  color: #fff;
}

.flow-arrow {
  color: var(--muted-2);
  flex: none;
}

.flow-split {
  margin-left: 4px;
  color: var(--muted);
  font-size: 11.5px;
}

.refresh-banner {
  margin-bottom: 14px;
}

.is-spinning {
  animation: ts-spin 0.8s linear infinite;
}

/* ---------- 加载 / 错误 / 空状态 ---------- */

.exp-skeleton {
  padding-top: 4px;
}

.exp-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  max-width: 600px;
  margin: 22px auto 0;
  padding: 44px 28px 36px;
  text-align: center;
}

.exp-state-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 62px;
  height: 62px;
  margin-bottom: 15px;
  border: 1px solid var(--danger-border);
  border-radius: 19px;
  background: var(--danger-soft);
  color: var(--danger-strong);
}

.exp-state h2 {
  font-size: 23px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.exp-state-msg {
  max-width: 460px;
  margin: 9px 0 10px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1.7;
  overflow-wrap: anywhere;
}

.exp-state-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 9px;
  margin-top: 18px;
}

.exp-state-hint {
  margin-top: 15px;
  color: var(--muted-2);
  font-size: 12px;
  line-height: 1.6;
}

.exp-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  max-width: 1000px;
  margin: 8px auto 0;
  padding: 40px 32px 32px;
  text-align: center;
  background: linear-gradient(180deg, #ffffff 0%, #fcfcff 100%);
}

.exp-empty-art {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 108px;
  height: 104px;
  margin-bottom: 18px;
}

.exp-empty-back {
  position: absolute;
  inset: 12px 14px 8px 12px;
  border-radius: 28px;
  background: linear-gradient(140deg, #eef0ff, #dfe4ff);
  transform: rotate(-7deg);
}

.exp-empty-main {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 78px;
  height: 78px;
  border: 1px solid var(--primary-border);
  border-radius: 23px;
  background: #fff;
  color: var(--primary);
  box-shadow: 0 12px 26px rgba(79, 70, 229, 0.16);
}

.exp-empty-float {
  position: absolute;
  right: 2px;
  bottom: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--evidence-border);
  border-radius: 12px;
  background: var(--evidence-soft);
  color: var(--evidence-strong);
  box-shadow: var(--shadow-sm);
  transform: rotate(6deg);
}

.exp-empty h2 {
  font-size: 27px;
  font-weight: 800;
  letter-spacing: -0.025em;
}

.exp-empty-lead {
  max-width: 690px;
  margin-top: 9px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1.8;
}

.exp-empty-lead b {
  color: var(--ink-2);
  font-weight: 700;
}

.cmd-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  width: 100%;
  margin-top: 22px;
  text-align: left;
}

.cmd-card {
  display: flex;
  flex-direction: column;
  padding: 13px 14px 12px;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: var(--surface-2);
}

.cmd-head {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.cmd-step {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 24px;
  height: 24px;
  border: 1px solid var(--primary-border);
  border-radius: 8px;
  background: var(--primary-soft);
  color: var(--primary-strong);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
}

.cmd-title {
  color: var(--ink);
  font-size: 13px;
  font-weight: 700;
  line-height: 1.5;
}

.cmd-sub {
  margin-top: 2px;
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.55;
}

.cmd-code {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: auto;
  padding: 7px 7px 7px 10px;
  border: 1px solid #2c3245;
  border-radius: 9px;
  background: #161a24;
  color: #e8ebf5;
  overflow-x: auto;
}

.cmd-code code {
  flex: 1;
  overflow-x: auto;
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.6;
  white-space: nowrap;
  padding: 1px 0;
  scrollbar-width: none;
}

.cmd-code code::-webkit-scrollbar {
  display: none;
}

.cmd-code .prompt {
  margin-right: 6px;
  color: #a5b4fc;
  user-select: none;
}

.copy-btn {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  flex: none;
  padding: 4px 7px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 7px;
  background: rgba(255, 255, 255, 0.08);
  color: #e8ebf5;
  font-size: 10.5px;
  font-weight: 600;
  line-height: 1.4;
  white-space: nowrap;
  cursor: pointer;
  transition: background-color 0.16s ease, border-color 0.16s ease;
}

.copy-btn:hover {
  background: rgba(255, 255, 255, 0.16);
}

.copy-btn.is-copied {
  border-color: rgba(134, 239, 172, 0.5);
  background: rgba(34, 197, 94, 0.18);
  color: #bbf7d0;
}

.exp-empty-next {
  display: inline-flex;
  align-items: flex-start;
  gap: 6px;
  max-width: 720px;
  margin-top: 18px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.65;
  text-align: left;
}

.exp-empty-next > .app-icon {
  margin-top: 2px;
  flex: none;
}

/* ---------- 运行概览 ---------- */

.run-card {
  padding: 17px 19px 15px;
}

.run-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px 16px;
}

.run-status {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--ok);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.01em;
}

.run-status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.14);
}

.run-title-wrap h2 {
  margin-top: 3px;
  font-size: 17px;
  font-weight: 800;
  letter-spacing: -0.01em;
  overflow-wrap: anywhere;
}

.run-id {
  font-weight: 600;
  color: var(--ink-2);
  font-size: 14px;
}

.run-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px 11px;
  padding-top: 2px;
  color: var(--muted);
  font-size: 12px;
}

.run-meta-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  white-space: nowrap;
}

.copy-mini {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 27px;
  padding: 0 8px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: #fff;
  color: var(--ink-2);
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  transition: border-color 0.16s ease, color 0.16s ease, background-color 0.16s ease;
}

.copy-mini:hover:not(:disabled) {
  border-color: var(--primary-border);
  color: var(--primary-strong);
  background: var(--primary-soft);
}

.copy-mini:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.copy-mini.is-copied {
  border-color: var(--ok-border);
  background: var(--ok-soft);
  color: var(--ok);
}

.threshold-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 7px 12px;
  margin-top: 12px;
  padding-top: 11px;
  border-top: 1px dashed var(--border);
}

.threshold-title {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
}

.threshold-title .mono {
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 500;
}

.threshold-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.threshold-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 5px 3px 9px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--surface-2);
  font-size: 12px;
  line-height: 1.5;
}

.threshold-mode {
  color: var(--ink-2);
  font-weight: 600;
  white-space: nowrap;
}

.threshold-mode .mono {
  color: var(--muted-2);
  font-size: 10px;
  font-weight: 500;
}

.threshold-value {
  display: inline-flex;
  align-items: center;
  height: 21px;
  padding: 0 6px;
  border-radius: 6px;
  background: var(--primary-soft);
  color: var(--primary-strong);
  font-size: 11.5px;
  font-weight: 700;
}

.threshold-value--null {
  background: var(--warn-soft);
  color: var(--warn);
  font-family: inherit;
  font-weight: 600;
}

.threshold-warning,
.threshold-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 9px;
  font-size: 12px;
  line-height: 1.6;
}

.threshold-warning {
  color: var(--warn);
}

.threshold-note {
  color: var(--muted);
}

.threshold-warning > .app-icon,
.threshold-note > .app-icon {
  margin-top: 2px;
  flex: none;
}

.run-notes {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 10px;
  padding-top: 9px;
  border-top: 1px dashed var(--border);
  color: var(--muted);
  font-size: 12px;
  line-height: 1.6;
}

.run-notes li {
  display: flex;
  align-items: flex-start;
  gap: 5px;
}

.run-notes li > .app-icon {
  margin-top: 2px;
  flex: none;
}

.run-extra-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
  gap: 13px;
  margin-top: 13px;
}

.run-extra-grid--tail {
  margin-top: 24px;
}

.run-extra h3 {
  flex-wrap: wrap;
}

.extra-count {
  margin-left: auto;
  color: var(--muted-2);
  font-family: var(--font-sans);
  font-size: 10.5px;
  font-weight: 500;
  white-space: nowrap;
}

.kv-grid--scroll {
  max-height: 252px;
  overflow-y: auto;
  padding-right: 6px;
  overscroll-behavior: contain;
}

.run-extra {
  padding: 13px 15px;
  border-radius: 15px;
}

.run-extra h3 {
  display: flex;
  align-items: center;
  gap: 5px;
  color: var(--ink);
  font-size: 13px;
  font-weight: 700;
}

.run-extra h3 .mono {
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 500;
}

.kv-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 8px 13px;
  margin-top: 9px;
}

.kv-item dt {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.45;
}

.kv-key {
  color: var(--muted-2);
  font-size: 9.5px;
}

.kv-item dd {
  margin-top: 2px;
  color: var(--ink-2);
  font-size: 12.5px;
  font-weight: 600;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.summary-text {
  margin-top: 8px;
  color: var(--ink-2);
  font-size: 12.5px;
  line-height: 1.7;
  white-space: pre-wrap;
}

/* ---------- 报告区块 ---------- */

.report-section {
  margin-top: 22px;
}

.section-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px 12px;
  margin-bottom: 8px;
  padding: 0 3px;
}

.section-index {
  margin-bottom: 3px;
  color: var(--primary);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.12em;
}

.section-head h2 {
  font-size: 19px;
  font-weight: 800;
  letter-spacing: -0.015em;
}

.section-tag {
  display: inline-flex;
  align-items: center;
  padding: 3px 8px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--muted);
  font-size: 11px;
  white-space: nowrap;
}

.report-card {
  padding: 15px 17px 12px;
  border-radius: 18px;
}

.report-caption {
  margin-bottom: 10px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.68;
}

.report-caption b {
  color: var(--ink-2);
  font-weight: 700;
}

.table-alert {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-bottom: 9px;
  padding: 8px 10px;
  border: 1px solid var(--warn-border);
  border-radius: 9px;
  background: var(--warn-soft);
  color: #8a4b0a;
  font-size: 12px;
  line-height: 1.55;
}

.table-alert > .app-icon {
  margin-top: 2px;
  flex: none;
}

.table-scroll {
  overflow-x: auto;
  margin: 0 -3px;
  padding: 0 3px;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
  color: var(--ink-2);
}

.metrics-table {
  min-width: 980px;
}

.data-table thead th {
  padding: 8px 9px;
  border-bottom: 1px solid var(--border-strong);
  background: #fbfbfd;
  color: var(--muted);
  font-size: 11px;
  font-weight: 700;
  line-height: 1.45;
  text-align: left;
  white-space: nowrap;
  vertical-align: bottom;
}

.data-table thead th:first-child {
  border-radius: 8px 0 0 0;
}

.data-table thead th:last-child {
  border-radius: 0 8px 0 0;
}

.mode-row td,
.mode-cell {
  padding: 10px 9px;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
  text-align: left;
}

.mode-cell {
  min-width: 116px;
  font-weight: 400;
}

.metrics-table tbody tr:last-child td,
.metrics-table tbody tr:last-child .mode-cell,
.matrix-table tbody tr:last-child td,
.matrix-table tbody tr:last-child .mode-cell {
  border-bottom: 0;
}

.mode-row {
  transition: background-color 0.14s ease;
}

.mode-row:hover td,
.mode-row:hover .mode-cell {
  background: #fcfcff;
}

/* 模式配色：始终与文字标签同时出现，不单靠颜色表意 */
.mode-keyword {
  --mc: #64748b;
  --mc-soft: #f1f5f9;
  --mc-border: #dbe2ea;
}
.mode-asr {
  --mc: #0f766e;
  --mc-soft: #e9f7f5;
  --mc-border: #b7e4dd;
}
.mode-ocr {
  --mc: #b45309;
  --mc-soft: #fff7e8;
  --mc-border: #fde3b3;
}
.mode-fusion {
  --mc: #4f46e5;
  --mc-soft: #eef0ff;
  --mc-border: #c9ccfd;
}

.mode-tag {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 7px;
  border: 1px solid var(--mc-border, var(--border));
  border-radius: 8px;
  background: var(--mc-soft, var(--surface-2));
  color: var(--mc, var(--ink-2));
  font-size: 12px;
  font-weight: 700;
  line-height: 1.45;
  white-space: nowrap;
}

.mode-tag--small {
  padding: 2px 6px;
  font-size: 11px;
}

.mode-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--mc, var(--muted));
  flex: none;
}

.mode-code {
  font-size: 10px;
  font-weight: 500;
  opacity: 0.66;
}

.mode-sub {
  display: block;
  margin-top: 4px;
  color: var(--muted-2);
  font-size: 11px;
  line-height: 1.4;
}

.ratio-cell {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 74px;
}

.ratio-value {
  color: var(--ink);
  font-size: 16px;
  font-weight: 800;
  line-height: 1.25;
  letter-spacing: -0.015em;
  white-space: nowrap;
}

.ratio-cell.is-empty .ratio-value {
  color: var(--muted-2);
  font-weight: 600;
}

.bar {
  display: block;
  width: 86px;
  max-width: 100%;
  height: 5px;
  overflow: hidden;
  border-radius: 999px;
  background: #eceef4;
}

.bar-fill {
  display: block;
  height: 100%;
  min-width: 0;
  border-radius: inherit;
  background: var(--mc, var(--primary));
  transition: width 0.3s ease;
}

.bar-fill.is-negative {
  background: linear-gradient(90deg, #fbbf24, #f59e0b);
}

.cell-sub {
  color: var(--muted-2);
  font-size: 10.5px;
  line-height: 1.4;
  white-space: nowrap;
}

.cell-sub--warn {
  color: var(--warn);
  font-weight: 600;
}

.ms-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.ms-value {
  color: var(--ink);
  font-size: 13.5px;
  font-weight: 700;
  line-height: 1.35;
  white-space: nowrap;
}

.sample-cell {
  display: flex;
  flex-direction: column;
  gap: 1px;
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.5;
  white-space: nowrap;
}

.sample-cell b {
  color: var(--ink-2);
  font-weight: 700;
}

.empty-metric-cell {
  color: var(--muted-2);
  font-size: 12px;
  font-style: italic;
}

.report-foot {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 8px;
  padding-top: 9px;
  border-top: 1px dashed var(--border);
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.6;
}

.report-foot > .app-icon {
  margin-top: 2px;
  flex: none;
}

/* ---------- 分题型矩阵 ---------- */

.matrix-toggle {
  display: inline-flex;
  gap: 2px;
  padding: 2px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--surface-2);
}

.toggle-btn {
  padding: 4px 10px;
  border: 0;
  border-radius: 7px;
  background: transparent;
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 600;
  line-height: 1.5;
  cursor: pointer;
  transition: background-color 0.16s ease, color 0.16s ease, box-shadow 0.16s ease;
}

.toggle-btn:hover {
  color: var(--ink);
}

.toggle-btn.is-active {
  background: #fff;
  color: var(--primary-strong);
  box-shadow: var(--shadow-sm);
}

.matrix-table {
  min-width: 780px;
}

.matrix-table .mode-cell--compact {
  min-width: 112px;
}

.matrix-cell {
  min-width: 102px;
}

.th-main {
  display: block;
  color: var(--ink-2);
  font-size: 11.5px;
  font-weight: 700;
}

.th-sub {
  display: block;
  margin-top: 1px;
  color: var(--muted-2);
  font-size: 9.5px;
  font-weight: 500;
}

/* ---------- 逐题明细 ---------- */

.trials-toolbar {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-bottom: 9px;
}

.filter-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 8px;
}

.filter-row--sub {
  padding-top: 7px;
  border-top: 1px dashed var(--border);
}

.filter-label {
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.02em;
  white-space: nowrap;
}

.filter-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 30px;
  padding: 0 9px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: #fff;
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
  transition: border-color 0.16s ease, background-color 0.16s ease, color 0.16s ease,
    box-shadow 0.16s ease;
}

.filter-chip:hover {
  border-color: var(--primary-border);
  background: #fbfbff;
}

.filter-chip.is-active {
  border-color: var(--primary);
  background: var(--primary);
  color: #fff;
  box-shadow: 0 3px 10px rgba(79, 70, 229, 0.2);
}

.filter-chip .app-icon {
  flex: none;
}

.filter-chip--fail.is-active {
  border-color: var(--danger);
  background: var(--danger);
  box-shadow: 0 3px 10px rgba(220, 38, 38, 0.2);
}

.filter-chip--fail:not(.is-active):hover {
  border-color: var(--danger-border);
  background: var(--danger-soft);
  color: var(--danger-strong);
}

.filter-code {
  font-size: 9.5px;
  font-weight: 500;
  opacity: 0.62;
}

.filter-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 17px;
  height: 16px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--surface-3);
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 9.5px;
  font-weight: 700;
  line-height: 1;
}

.filter-chip.is-active .filter-count {
  background: rgba(255, 255, 255, 0.22);
  color: #fff;
}

.filter-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--mc, var(--muted));
  flex: none;
}

.filter-dot.keyword,
.chip-keyword {
  --mc: #64748b;
}
.filter-dot.asr,
.chip-asr {
  --mc: #0f766e;
}
.filter-dot.ocr,
.chip-ocr {
  --mc: #b45309;
}
.filter-dot.fusion,
.chip-fusion {
  --mc: #4f46e5;
}

.filter-chip.is-active .filter-dot {
  background: #fff;
}

.filter-select-wrap {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.filter-select {
  height: 30px;
  padding: 0 7px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: #fff;
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}

.filter-result {
  margin-left: auto;
  color: var(--muted);
  font-size: 12px;
  white-space: nowrap;
}

.filter-result b {
  color: var(--ink);
  font-weight: 700;
}

.filter-reset {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 3px 6px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--primary-strong);
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}

.filter-reset:hover {
  background: var(--primary-soft);
}

.trials-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 7px;
  padding: 28px 16px 24px;
  color: var(--muted);
  font-size: 13px;
  text-align: center;
}

.trials-scroll {
  max-height: 640px;
  overflow: auto;
  margin: 0 -3px;
  padding: 0 3px;
  border-radius: 8px;
}

.trials-table {
  min-width: 1080px;
}

.trials-table thead th {
  position: sticky;
  top: 0;
  z-index: 3;
  background: #f7f8fc;
  box-shadow: inset 0 -1px 0 var(--border-strong);
  border-bottom: 0;
  border-radius: 0;
}

.trial-row td {
  padding: 8px 7px;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
  font-size: 12px;
  line-height: 1.5;
  transition: background-color 0.14s ease;
}

.trial-row:hover td {
  background: #fbfbfe;
}

.trial-row.is-failure td {
  background: #fff8f8;
}

.trial-row.is-failure td:first-child {
  box-shadow: inset 3px 0 0 #ef4444;
}

.trial-row.is-failure:hover td {
  background: #fff3f3;
}

.trial-row.is-expanded td {
  background: #f6f6ff;
}

.trial-id {
  white-space: nowrap;
}

.question-id {
  color: var(--ink-2);
  font-size: 11.5px;
  font-weight: 700;
}

.type-tag {
  display: inline-flex;
  align-items: center;
  padding: 2px 6px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface-2);
  color: var(--ink-2);
  font-size: 11px;
  font-weight: 600;
  line-height: 1.5;
  white-space: nowrap;
}

.type-tag.is-absent {
  border-color: var(--warn-border);
  background: var(--warn-soft);
  color: var(--warn);
}

.trial-query-cell {
  min-width: 210px;
  max-width: 290px;
}

.trial-query {
  display: -webkit-box;
  overflow: hidden;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 600;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.is-failure .trial-query {
  color: #7f1d1d;
}

.trial-alias {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-top: 2px;
  color: var(--muted-2);
  font-size: 10.5px;
  white-space: nowrap;
}

.hit {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11.5px;
  font-weight: 700;
  white-space: nowrap;
}

.hit-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 17px;
  height: 17px;
  border-radius: 50%;
  font-size: 10.5px;
  font-weight: 800;
  line-height: 1;
  flex: none;
}

.hit--yes {
  color: var(--ok);
}

.hit--yes .hit-mark {
  border: 1px solid var(--ok-border);
  background: var(--ok-soft);
}

.hit--no {
  color: var(--danger-strong);
}

.hit--no .hit-mark {
  border: 1px solid var(--danger-border);
  background: var(--danger-soft);
}

.hit--null {
  color: var(--muted-2);
}

.anchor-time {
  color: var(--ink-2);
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 600;
  white-space: nowrap;
}

.trial-status {
  gap: 3px;
  padding: 2px 6px;
  font-size: 10.5px;
}

.status-code {
  font-size: 9px;
  font-weight: 500;
  opacity: 0.62;
}

.trial-error-cell {
  white-space: nowrap;
}

.err-line {
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--ink-2);
  font-size: 11px;
  line-height: 1.55;
}

.err-key {
  color: var(--muted-2);
  font-size: 10px;
}

.trial-link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  color: var(--primary-strong);
  font-size: 11.5px;
  font-weight: 600;
  white-space: nowrap;
}

.trial-link:hover {
  text-decoration: underline;
  text-underline-offset: 2px;
}

.expand-cell {
  text-align: center;
  white-space: nowrap;
}

.row-expand {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: #fff;
  color: var(--muted);
  cursor: pointer;
  transition: border-color 0.16s ease, color 0.16s ease, background-color 0.16s ease;
}

.row-expand:hover {
  border-color: var(--primary-border);
  background: var(--primary-soft);
  color: var(--primary-strong);
}

.row-caret {
  transition: transform 0.18s ease;
}

.row-caret.open {
  transform: rotate(180deg);
}

.trial-detail-row td {
  padding: 0 9px 12px;
  border-bottom: 1px solid var(--border);
  background: #f6f6ff;
}

.trial-detail {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 12px 10px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: #fff;
  box-shadow: var(--shadow-xs);
}

.td-title {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-bottom: 6px;
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 700;
}

.td-title .mono {
  color: var(--muted-2);
  font-size: 10px;
  font-weight: 500;
}

.interval-list {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.interval-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 8px;
  border: 1px solid var(--evidence-border);
  border-radius: 8px;
  background: var(--evidence-soft);
  color: var(--evidence-strong);
  font-size: 11.5px;
  font-weight: 600;
  line-height: 1.5;
}

.interval-raw {
  font-size: 9.5px;
  font-weight: 500;
  opacity: 0.68;
}

.td-empty {
  color: var(--muted);
  font-size: 12px;
  line-height: 1.6;
}

.td-hits {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.td-hit {
  display: flex;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 5px 8px;
  padding: 6px 8px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--surface-2);
  font-size: 12px;
  line-height: 1.55;
}

.td-hit-rank {
  padding-top: 2px;
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 10px;
}

.td-hit-time {
  padding-top: 1px;
  color: var(--ink-2);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
}

.td-hit-text {
  flex: 1;
  min-width: 160px;
  color: var(--ink-2);
  overflow-wrap: anywhere;
}

.td-hit-score {
  padding-top: 2px;
  color: var(--primary-strong);
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 700;
  white-space: nowrap;
}

.td-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  color: var(--muted);
  font-size: 11px;
}

.td-meta-item {
  white-space: nowrap;
}

.td-meta-item .mono {
  color: var(--muted-2);
  font-size: 10px;
}

/* ---------- 口径 ---------- */

.defs-card {
  margin-top: 22px;
  padding: 15px 18px 13px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.7);
  box-shadow: none;
}

.defs-head {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 7px;
  color: var(--ink-2);
}

.defs-head h3 {
  font-size: 13px;
  font-weight: 700;
}

.defs-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding-left: 1px;
}

.defs-list li {
  position: relative;
  padding-left: 12px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.7;
}

.defs-list li::before {
  content: "";
  position: absolute;
  left: 0;
  top: 9px;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--border-strong);
}

.defs-list b {
  color: var(--ink-2);
  font-weight: 700;
}

.defs-list .mono {
  padding: 0 3px;
  border-radius: 4px;
  background: var(--surface-3);
  color: var(--ink-2);
  font-size: 11px;
}

/* ---------- 响应式 ---------- */

@media (max-width: 860px) {
  .exp-head {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  .exp-head-actions {
    padding-bottom: 0;
  }
  .exp-empty {
    padding: 30px 18px 26px;
  }
  .cmd-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .exp-page {
    padding-left: 14px;
    padding-right: 14px;
  }
  .exp-head {
    padding-top: 6px;
  }
  .exp-lead {
    font-size: 13.5px;
  }
  .run-card {
    padding: 14px 13px 12px;
  }
  .report-card {
    padding: 12px 11px 10px;
  }
  .run-extra-grid {
    grid-template-columns: 1fr;
  }
  .section-head h2 {
    font-size: 17px;
  }
  .section-tag {
    display: none;
  }
  .filter-result {
    margin-left: 0;
  }
  .exp-empty-next {
    text-align: left;
  }
  .defs-card {
    padding: 13px 13px 11px;
  }
}
/* ===== 2026-12 视觉升级：实验报告（编辑式数据页） ===== */

.exp-page {
  max-width: 1360px;
}

.exp-head {
  align-items: flex-end;
  padding: 46px 2px 24px;
  margin-bottom: 0;
  border-bottom: 1px solid var(--border);
}

.exp-head h1 {
  font-family: var(--font-display);
  font-size: clamp(38px, 4.4vw, 58px);
  font-weight: 900;
  line-height: 1.15;
  letter-spacing: -0.02em;
}

.exp-lead {
  max-width: 640px;
  margin-top: 16px;
  color: var(--muted);
  font-size: 15px;
  line-height: 1.85;
}

.exp-flow {
  display: none;
}

.exp-head-actions .btn {
  border-color: var(--border-strong);
  background: transparent;
  font-weight: 500;
  font-size: 12px;
}

.run-card {
  margin-top: 26px;
  padding: 24px 26px 20px;
  border-radius: 14px;
  background: var(--surface);
  box-shadow: var(--shadow);
}

.run-status {
  gap: 6px;
  color: var(--muted);
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.06em;
}

.run-status-dot {
  width: 6px;
  height: 6px;
  background: var(--ok);
  box-shadow: none;
}

.run-title-wrap h2 {
  display: block;
  margin-top: 4px;
  font-family: var(--font-display);
  font-size: 29px;
  font-weight: 900;
  letter-spacing: -0.012em;
}

.run-title-wrap h2 .run-id {
  margin-left: 6px;
}

.run-id {
  color: var(--ink-2);
  font-family: var(--font-mono);
  font-size: 13.5px;
  font-weight: 500;
  letter-spacing: 0;
}

.run-meta {
  gap: 4px 12px;
  color: var(--muted);
  font-size: 11.5px;
}

.copy-mini {
  height: 26px;
  border-color: var(--border);
  border-radius: 6px;
  background: transparent;
  color: var(--muted);
  font-size: 11px;
  font-weight: 500;
}

.copy-mini:hover:not(:disabled) {
  border-color: var(--ink);
  background: transparent;
  color: var(--ink);
}

.threshold-row {
  gap: 10px 16px;
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}

.threshold-title {
  gap: 0;
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.1em;
}

.threshold-chips {
  gap: 8px 22px;
}

.threshold-chip {
  gap: 8px;
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  font-size: 12px;
}

.threshold-mode {
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 400;
}

.threshold-mode .mono {
  display: none;
}

.threshold-value {
  height: auto;
  padding: 0;
  border-radius: 0;
  background: transparent;
  color: var(--ink);
  font-family: var(--font-serif-num);
  font-size: 17px;
  font-weight: 700;
  letter-spacing: 0;
}

.threshold-warning,
.threshold-note {
  margin-top: 10px;
  font-size: 11.5px;
}

.run-notes {
  display: none;
}

/* 章节 */
.report-section {
  margin-top: 36px;
}

.section-head {
  align-items: center;
  margin-bottom: 10px;
  padding: 0 2px;
}

.section-index,
.section-tag {
  display: none;
}

.section-head h2 {
  font-family: var(--font-display);
  font-size: 29px;
  font-weight: 900;
  letter-spacing: -0.012em;
  line-height: 1.25;
}

.report-card {
  padding: 8px 0 0;
  border: 0;
  border-top: 1px solid var(--ink);
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.report-caption,
.report-foot {
  display: none;
}

.table-scroll {
  margin: 0;
  padding: 0;
}

.data-table {
  font-size: 12.5px;
  color: var(--ink-2);
}

.data-table thead th {
  padding: 10px 10px;
  border-bottom: 1px solid var(--border-strong);
  border-radius: 0 !important;
  background: transparent;
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.06em;
  line-height: 1.5;
}

.mode-row td,
.mode-cell {
  padding: 13px 10px;
  border-bottom: 1px solid var(--border);
}

.metrics-table tbody tr:last-child td,
.metrics-table tbody tr:last-child .mode-cell,
.matrix-table tbody tr:last-child td,
.matrix-table tbody tr:last-child .mode-cell {
  border-bottom: 1px solid var(--border-strong);
}

.mode-cell {
  min-width: 104px;
}

.mode-keyword {
  --mc: #6e6657;
  --mc-soft: var(--surface-2);
  --mc-border: var(--border);
}
.mode-asr {
  --mc: var(--speech);
  --mc-soft: var(--speech-soft);
  --mc-border: var(--speech-border);
}
.mode-ocr {
  --mc: var(--evidence-strong);
  --mc-soft: var(--evidence-soft);
  --mc-border: var(--evidence-border);
}
.mode-fusion {
  --mc: #2c3f5e;
  --mc-soft: #e9edf3;
  --mc-border: #c7d1df;
}

.mode-tag {
  gap: 6px;
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 600;
}

.mode-dot {
  width: 6px;
  height: 6px;
}

.mode-code,
.mode-sub {
  display: none;
}

.ratio-cell {
  gap: 4px;
  min-width: 68px;
}

.ratio-value {
  font-family: var(--font-serif-num);
  font-size: 19px;
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: -0.01em;
}

.bar {
  width: 76px;
  height: 3px;
  border-radius: 2px;
  background: var(--surface-3);
}

.bar-fill {
  border-radius: 2px;
  background: var(--mc, var(--ink-2));
}

.bar-fill.is-negative {
  background: var(--evidence);
}

.metrics-table .cell-sub {
  display: none;
}

.cell-sub {
  color: var(--muted-2);
  font-size: 10px;
  letter-spacing: 0.02em;
}

.ms-cell {
  gap: 0;
}

.ms-value {
  font-family: var(--font-serif-num);
  font-size: 15.5px;
  font-weight: 700;
}

.ms-p95 {
  color: var(--muted-2);
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 400;
  white-space: nowrap;
}

.sample-cell {
  color: var(--muted);
  font-size: 11px;
}

.sample-cell b {
  color: var(--ink);
  font-family: var(--font-serif-num);
  font-size: 13px;
  font-weight: 700;
}

.matrix-table {
  min-width: 860px;
}

.matrix-table th {
  vertical-align: bottom;
}

.matrix-table thead th {
  padding-bottom: 11px;
}

.matrix-table td {
  padding: 12px 10px;
}

.matrix-cell .ratio-value {
  font-size: 18px;
}

.matrix-table .cell-sub {
  font-family: var(--font-mono);
  font-size: 9.5px;
  color: var(--muted-2);
}

.th-main {
  color: var(--muted);
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.02em;
}

.th-sub {
  margin-top: 2px;
  color: var(--muted-2);
  font-size: 9.5px;
  font-weight: 400;
  letter-spacing: 0.04em;
}

.matrix-toggle {
  border: 1px solid var(--border-strong);
  border-radius: 7px;
  background: transparent;
  padding: 2px;
}

.toggle-btn {
  border-radius: 5px;
  font-size: 11px;
  font-weight: 500;
}

.toggle-btn.is-active {
  background: var(--ink) !important;
  color: var(--surface) !important;
  box-shadow: none !important;
}

/* 逐题明细 */
.trials-toolbar {
  padding: 4px 0 14px;
  gap: 8px 16px;
}

.filter-row {
  gap: 6px 8px;
}

.filter-label {
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.08em;
}

.filter-chip {
  padding: 3px 9px;
  border-color: var(--border);
  border-radius: 5px;
  background: transparent;
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 500;
}

.filter-chip:hover {
  border-color: var(--border-strong);
  background: var(--surface-2);
}

.filter-chip.is-active {
  border-color: var(--ink) !important;
  background: var(--ink) !important;
  color: var(--surface) !important;
  box-shadow: none !important;
}

.filter-chip.is-active .filter-count {
  background: rgba(251, 249, 244, 0.18) !important;
  color: var(--surface) !important;
}

.filter-chip.is-active .filter-dot {
  background: var(--surface) !important;
}

.filter-chip--fail.is-active {
  border-color: var(--primary) !important;
  background: var(--primary) !important;
}

.filter-code,
.status-code,
.trial-alias {
  display: none;
}

.filter-count {
  background: transparent;
  color: var(--muted-2);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 400;
}

.filter-select {
  height: 28px;
  border-color: var(--border);
  border-radius: 5px;
  background: transparent;
  font-size: 11.5px;
}

.filter-result {
  color: var(--muted-2);
  font-size: 10.5px;
}

.filter-reset {
  font-size: 11px;
  color: var(--muted);
}

.trials-scroll {
  margin: 0;
  padding: 0;
  max-height: 620px;
  border-top: 1px solid var(--border-strong);
  border-bottom: 1px solid var(--border-strong);
  border-radius: 0;
}

.trials-table {
  min-width: 1000px;
}

.trials-table thead th {
  background: var(--surface);
  box-shadow: inset 0 -1px 0 var(--border);
  border-bottom: 0;
  padding: 9px 7px;
}

.trial-row td {
  padding: 9px 7px;
  border-bottom: 1px solid var(--border);
  font-size: 12px;
}

.trial-row:hover td {
  background: var(--surface-2);
}

.trial-row.is-failure td {
  background: #fbf1ed;
}

.trial-row.is-failure td:first-child {
  box-shadow: inset 2px 0 0 var(--primary);
}

.trial-row.is-failure:hover td {
  background: #f8eae4;
}

.trial-row.is-expanded td {
  background: var(--surface-2);
}

.is-failure .trial-query {
  color: var(--ink);
}

.question-id {
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 500;
}

.type-tag {
  padding: 1px 6px;
  border: 0;
  border-radius: 0;
  background: transparent;
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 500;
  font-weight: 500;
}

.type-tag.is-absent {
  border: 0;
  background: transparent;
  color: var(--evidence-strong);
}

.trial-query {
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1.55;
}

.trial-link {
  color: var(--ink-2);
  font-size: 11px;
  font-weight: 500;
}

.trial-link:hover {
  color: var(--primary-strong);
}

.trial-status {
  padding: 1px 7px;
  border-radius: 4px;
  background: transparent;
  font-size: 10.5px;
  font-weight: 500;
  gap: 3px;
}

.badge-ok.trial-status {
  color: var(--ok);
  border-color: var(--ok-border);
}

.badge-warn.trial-status {
  color: var(--warn);
  border-color: var(--warn-border);
}

.hit {
  font-size: 11px;
  font-weight: 500;
  gap: 3px;
}

.hit--yes {
  color: var(--ok);
}

.hit--no {
  color: var(--primary-strong);
}

.hit-mark {
  font-family: var(--font-sans);
  font-weight: 700;
}

.anchor-time {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 400;
  color: var(--ink-2);
}

.trial-error-cell {
  font-size: 10.5px;
}

.err-key {
  color: var(--muted-2);
}

.trial-detail {
  background: var(--surface-2);
  border-radius: 0;
}

.td-title {
  color: var(--ink-2);
  font-size: 11px;
  letter-spacing: 0.02em;
}

.td-title .mono {
  display: none;
}

.td-hit {
  font-size: 11.5px;
}

.td-meta {
  font-size: 10.5px;
  color: var(--muted-2);
}

/* 配置 / 校准 / 口径 */
.run-extra-grid {
  gap: 16px;
  margin-top: 34px;
  align-items: start;
}

.run-extra summary {
  display: flex;
  align-items: baseline;
  gap: 8px;
  list-style: none;
  cursor: pointer;
}

.run-extra summary::-webkit-details-marker {
  display: none;
}

.run-extra summary::after {
  content: "展开";
  margin-left: auto;
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.04em;
}

.run-extra[open] summary::after {
  content: "收起";
}

.run-extra .extra-title {
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.run-extra .extra-count {
  display: inline;
  color: var(--muted-2);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 400;
  letter-spacing: 0;
}

.run-extra .kv-grid {
  margin-top: 12px;
}

.run-extra {
  padding: 16px 18px 18px;
  border-radius: 10px;
  background: transparent;
  border-top: 1px solid var(--ink);
  border-left: 0;
  border-right: 0;
  border-bottom: 0;
}

.run-extra h3 {
  margin-bottom: 10px;
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.kv-grid--scroll {
  max-height: none !important;
  overflow: visible !important;
  padding-right: 0 !important;
}

.run-extra h3 .mono,
.extra-count {
  display: none;
}

.kv-item dt {
  color: var(--muted-2);
  font-size: 10px;
  letter-spacing: 0.04em;
}

.kv-key {
  display: none;
}

.kv-item dd {
  color: var(--ink-2);
  font-size: 11.5px;
}

.defs-card {
  margin-top: 28px;
  padding: 22px 2px 0;
  border: 0;
  border-top: 1px solid var(--ink);
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.defs-head {
  gap: 7px;
  align-items: baseline;
}

.defs-head h3 {
  font-family: var(--font-display);
  font-size: 21px;
  font-weight: 900;
  letter-spacing: -0.01em;
}

.defs-list {
  margin-top: 10px;
  gap: 7px;
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.8;
}

.defs-list b {
  color: var(--ink-2);
  font-weight: 600;
}

.defs-list .mono {
  color: var(--ink-2);
  font-size: 0.95em;
}

@media (max-width: 720px) {
  .exp-head {
    padding-top: 32px;
  }
  .run-card {
    padding: 18px 16px 15px;
  }
  .section-head h2 {
    font-size: 24px;
  }
}
</style>
