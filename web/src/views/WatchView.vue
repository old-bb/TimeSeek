<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import {
  errorInfo,
  frameImageUrl,
  getJob,
  getTimeline,
  getVideo,
  isAbortError,
  mediaUrl,
  retryVideo,
  searchVideo,
} from '../api'
import type { ErrorInfo } from '../api'
import type {
  Frame,
  Hit,
  Job,
  SearchMode,
  SearchRequest,
  SearchResult,
  SearchStatus,
  Timeline,
  Utterance,
  Video,
} from '../types'
import {
  CHANNEL_META,
  MODE_META,
  MODE_ORDER,
  STATUS_META,
  hitKey,
  isSearchMode,
  jobErrorMessage,
  jobStageMeta,
  jobStateMeta,
  modeLabel,
  normalizeChannels,
  searchErrorHint,
} from '../utils/labels'
import { fmtTime, fmtTimePrecise } from '../utils/format'
import { tidyOcrText } from '../utils/text'
import EvidenceCard from '../components/EvidenceCard.vue'
import Icon from '../components/Icon.vue'

/**
 * 证据工作台：
 *  - 先读 Video + Timeline；未就绪时每秒轮询 latest_job，就绪后自动载入时间轴。
 *  - 检索用请求序号 + AbortController 丢弃过期响应。
 *  - 只有用户点击证据 / 字幕 / 关键帧 / 锚点才 set currentTime；timeupdate 只读取位置用于高亮。
 *  - 跳转后等待 seeked 校验误差（≤1s），再尝试 play()；被浏览器拒绝则保留位置并提示点播放。
 */
const props = defineProps<{ id: string }>()
const route = useRoute()

/* ============================== 页面状态机 ============================== */

type Phase = 'loading' | 'processing' | 'failed' | 'ready' | 'error'

interface PageError {
  title: string
  message: string
  code: string
  status: number
}

const phase = ref<Phase>('loading')
const video = ref<Video | null>(null)
const job = ref<Job | null>(null)
const timeline = ref<Timeline | null>(null)
const pageError = ref<PageError | null>(null)
const pageActionError = ref<string | null>(null)
const retrying = ref(false)
const pollError = ref('')

let pollTimer: number | null = null
let pollJobId: string | null = null
let pollBusy = false
let pollGeneration = 0
let disposed = false

const channels = computed(() => normalizeChannels(video.value?.channels))
const hasAsr = computed(() => channels.value.includes('asr'))
const hasOcr = computed(() => channels.value.includes('ocr'))
const anyChannel = computed(() => hasAsr.value || hasOcr.value)
const activeRev = computed(() => timeline.value?.rev || video.value?.active_rev || '')
const videoSrc = computed(() => (video.value ? mediaUrl(video.value) : ''))
const stateMeta = computed(() =>
  job.value ? jobStateMeta(job.value.state) : { label: '', tone: 'neutral' as const },
)
const stageMeta = computed(() => jobStageMeta(job.value?.stage))
const jobMessage = computed(() => (job.value ? jobErrorMessage(job.value) : ''))
const warnings = computed(() =>
  Array.isArray(job.value?.warnings)
    ? job.value!.warnings.filter((item): item is string => typeof item === 'string' && item.trim() !== '')
    : [],
)
const isInterrupted = computed(() => job.value?.state === 'interrupted')
const retryDisabled = computed(() => retrying.value || job.value?.retryable === false)

function showPageError(err: unknown, fallbackTitle: string): void {
  const info = errorInfo(err)
  let title = fallbackTitle
  if (info.status === 404) title = '视频不存在'
  else if (info.code === 'NETWORK_ERROR') title = '无法连接后端服务'
  pageError.value = { title, message: info.message, code: info.code, status: info.status }
  phase.value = 'error'
}

function stopPolling(): void {
  pollGeneration += 1
  pollJobId = null
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
}

function startPolling(jobId: string): void {
  stopPolling()
  pollJobId = jobId
  const generation = pollGeneration
  pollTimer = window.setInterval(() => {
    void pollJob(jobId, generation)
  }, 1000)
}

async function pollJob(jobId: string, generation: number): Promise<void> {
  if (disposed || pollBusy || generation !== pollGeneration || pollJobId !== jobId) return
  pollBusy = true
  try {
    const next = await getJob(jobId)
    if (disposed || generation !== pollGeneration || pollJobId !== jobId) return
    job.value = next
    if (video.value) video.value.latest_job = next
    pollError.value = ''
    if (next.state === 'ready') {
      stopPolling()
      await onJobReady()
    } else if (next.state === 'failed' || next.state === 'interrupted') {
      stopPolling()
      phase.value = 'failed'
    }
  } catch (err) {
    if (disposed || generation !== pollGeneration || pollJobId !== jobId) return
    const info = errorInfo(err)
    pollError.value = info.message
    if (info.status === 404) {
      stopPolling()
      showPageError(err, '解析任务不存在')
    }
  } finally {
    pollBusy = false
  }
}

async function loadTimeline(): Promise<void> {
  pageError.value = null
  phase.value = 'loading'
  try {
    const tl = await getTimeline(props.id)
    if (disposed) return
    timeline.value = tl
    if (video.value && tl.rev && !video.value.active_rev) {
      video.value.active_rev = tl.rev
    }
    phase.value = 'ready'
    ensureModeAvailable()
    if (pendingAutoSearch) {
      pendingAutoSearch = false
      void (async () => {
        await submitSearch()
        if (disposed) return
        await nextTick()
        applyInitialSeek()
      })()
    } else {
      void nextTick(() => applyInitialSeek())
    }
  } catch (err) {
    if (disposed) return
    showPageError(err, '时间轴加载失败')
  }
}

async function onJobReady(): Promise<void> {
  phase.value = 'loading'
  pageError.value = null
  try {
    const fresh = await getVideo(props.id)
    if (disposed) return
    video.value = fresh
    job.value = fresh.latest_job
    document.title = `${fresh.name} · 证据工作台 · TimeSeek 知识时光机`
  } catch (err) {
    if (disposed) return
    pollError.value = errorInfo(err).message
  }
  if (disposed) return
  await loadTimeline()
}

async function bootstrap(): Promise<void> {
  stopPolling()
  phase.value = 'loading'
  pageError.value = null
  pageActionError.value = null
  pollError.value = ''
  try {
    const fresh = await getVideo(props.id)
    if (disposed) return
    video.value = fresh
    job.value = fresh.latest_job
    document.title = `${fresh.name} · 证据工作台 · TimeSeek 知识时光机`
    applyRouteQuery()
    const latest = fresh.latest_job
    if (!latest) {
      pageError.value = {
        title: '视频缺少任务信息',
        message: '服务返回的视频记录没有 latest_job，无法判断解析状态。请返回视频库重试。',
        code: 'BAD_RESPONSE',
        status: 0,
      }
      phase.value = 'error'
      return
    }
    if (latest.state === 'ready') {
      await loadTimeline()
    } else if (latest.state === 'failed' || latest.state === 'interrupted') {
      phase.value = 'failed'
    } else {
      enterProcessing(latest.id)
    }
  } catch (err) {
    if (disposed) return
    showPageError(err, '无法打开工作台')
  }
}

function enterProcessing(jobId: string): void {
  phase.value = 'processing'
  pollError.value = ''
  startPolling(jobId)
}

async function reloadAll(): Promise<void> {
  stopPolling()
  pageError.value = null
  pageActionError.value = null
  pollError.value = ''
  timeline.value = null
  resetSearchState()
  phase.value = 'loading'
  await bootstrap()
}

async function retryFromFailed(): Promise<void> {
  if (retrying.value) return
  retrying.value = true
  pageActionError.value = null
  try {
    const res = await retryVideo(props.id)
    if (disposed) return
    const queued: Job = {
      id: res.job_id,
      video_id: props.id,
      rev: '',
      state: 'queued',
      stage: null,
      elapsed_ms: 0,
      error_code: null,
      warnings: [],
      retryable: false,
      updated_at: new Date().toISOString(),
    }
    job.value = queued
    if (video.value) video.value.latest_job = queued
    enterProcessing(res.job_id)
  } catch (err) {
    if (disposed) return
    pageActionError.value = `重试失败：${errorInfo(err).message}`
  } finally {
    retrying.value = false
  }
}

/* ============================== 路线参数与检索模式 ============================== */

function firstQueryValue(value: unknown): string {
  if (Array.isArray(value)) return typeof value[0] === 'string' ? value[0] : ''
  return typeof value === 'string' ? value : ''
}

const initialQuery = firstQueryValue(route.query.q).slice(0, 200)
const initialModeRaw = firstQueryValue(route.query.mode)
let wantedMode: SearchMode | null = isSearchMode(initialModeRaw) ? initialModeRaw : null
const initialFrom = firstQueryValue(route.query.from)
const initialSeekPlay = firstQueryValue(route.query.play) === '1'
const initialSeekLabel =
  initialFrom === 'handout'
    ? '讲义位置'
    : initialFrom === 'assistant'
      ? '回答出处'
      : initialFrom === 'plan'
        ? '学习计划'
        : initialFrom === 'practice'
          ? '闯关知识点'
          : '指定位置'

/** 讲义/回答里的深链用 ?t=<毫秒> 定位；也接受 46s 或 00:46 的写法。 */
function parseSeekMs(rawValue: unknown): number | null {
  const raw = firstQueryValue(rawValue).trim()
  if (!raw) return null
  const clock = raw.match(/^(\d+):([0-5]?\d(?:\.\d+)?)$/)
  if (clock) return Math.round((Number(clock[1]) * 60 + Number(clock[2])) * 1000)
  if (/^\d+(?:\.\d+)?s$/.test(raw)) return Math.round(Number(raw.slice(0, -1)) * 1000)
  const ms = Number(raw)
  return Number.isFinite(ms) && ms >= 0 ? Math.round(ms) : null
}

const initialSeekMs = parseSeekMs(route.query.t)
let initialSeekPending = initialSeekMs !== null

const query = ref(initialQuery)
/** 从实验报告 / 分享链接带 ?q= 进入时，就绪后自动执行一次检索（仅首次）。 */
let pendingAutoSearch = initialQuery.trim() !== ''
const mode = ref<SearchMode>('fusion')
const topK = ref(3)
const topKOptions = [1, 2, 3, 4, 5]
const exampleQueries = [
  '为什么训练变好了，新数据却更差',
  'Early Stopping',
  '耐心值是多少',
]

interface ModeOption {
  mode: SearchMode
  label: string
  code: string
  desc: string
  enabled: boolean
  reason: string
}

const modeOptions = computed<ModeOption[]>(() =>
  MODE_ORDER.map((item) => {
    let enabled = true
    let reason = ''
    if (item === 'asr' && !hasAsr.value) {
      enabled = false
      reason = '该视频没有可用的语音转写（缺少 asr 通道）'
    } else if (item === 'ocr' && !hasOcr.value) {
      enabled = false
      reason = '该视频没有可用的画面文字（缺少 ocr 通道）'
    } else if (item === 'fusion' && !anyChannel.value) {
      enabled = false
      reason = '该视频没有可用的语音或画面通道'
    }
    return {
      mode: item,
      label: MODE_META[item].label,
      code: MODE_META[item].code,
      desc: MODE_META[item].desc,
      enabled,
      reason,
    }
  }),
)

const modeAvailability = computed<Record<SearchMode, { enabled: boolean; reason: string }>>(() => {
  const map = {} as Record<SearchMode, { enabled: boolean; reason: string }>
  for (const option of modeOptions.value) {
    map[option.mode] = { enabled: option.enabled, reason: option.reason }
  }
  return map
})

const channelNotice = computed(() => {
  if (hasAsr.value && hasOcr.value) return ''
  if (hasAsr.value) {
    return '当前视频仅含语音通道：「仅画面 ocr」已禁用，融合模式将只使用语音证据。'
  }
  if (hasOcr.value) {
    return '当前视频仅含画面通道：「仅语音 asr」已禁用，融合模式将只使用画面证据。'
  }
  return '当前视频未检测到可用的语音或画面通道，仅「关键词」模式可用。'
})

function ensureModeAvailable(): void {
  if (modeAvailability.value[mode.value]?.enabled) return
  mode.value = modeAvailability.value.fusion?.enabled ? 'fusion' : 'keyword'
}

function applyRouteQuery(): void {
  if (wantedMode) {
    if (modeAvailability.value[wantedMode]?.enabled) mode.value = wantedMode
    wantedMode = null
  }
  ensureModeAvailable()
}

function chooseMode(next: SearchMode): void {
  if (!modeAvailability.value[next]?.enabled) return
  if (mode.value !== next) {
    mode.value = next
    if (inputError.value) inputError.value = ''
  }
}

/* ============================== 检索请求 ============================== */

type SearchState = 'idle' | 'loading' | 'done' | 'error'

const queryInputEl = ref<HTMLInputElement | null>(null)
const composing = ref(false)
const inputError = ref('')
const searchState = ref<SearchState>('idle')
const result = ref<SearchResult | null>(null)
const searchError = ref<ErrorInfo | null>(null)
const submittedQuery = ref('')
const evaluatedMode = ref<SearchMode>('fusion')

let searchSeq = 0
let searchController: AbortController | null = null

const searching = computed(() => searchState.value === 'loading')
const resultHits = computed<Hit[]>(() => result.value?.hits ?? [])
const statusInfo = computed(() => {
  const status = result.value?.status
  return status ? STATUS_META[status] ?? STATUS_META.weak : STATUS_META.weak
})
const alternativeModes = computed(() => {
  const current = result.value?.mode ?? evaluatedMode.value
  return modeOptions.value
    .filter((option) => option.enabled && option.mode !== current)
    .map((option) => ({
      mode: option.mode,
      label: MODE_META[option.mode].label,
      icon:
        option.mode === 'fusion'
          ? 'sparkles'
          : option.mode === 'keyword'
            ? 'search'
            : option.mode === 'ocr'
              ? 'screen'
              : 'volume',
    }))
})

function normalizeSearchResult(raw: SearchResult): SearchResult {
  const hits = Array.isArray(raw?.hits) ? raw.hits : []
  let status: SearchStatus
  if (raw?.status === 'ok' || raw?.status === 'weak' || raw?.status === 'empty') {
    status = raw.status
  } else {
    // 未知状态不冒充“证据充分”。
    status = hits.length ? 'weak' : 'empty'
  }
  const elapsed = Number(raw?.elapsed_ms)
  return {
    rev: typeof raw?.rev === 'string' ? raw.rev : activeRev.value,
    mode: isSearchMode(raw?.mode) ? raw.mode : mode.value,
    status,
    elapsed_ms: Number.isFinite(elapsed) ? elapsed : 0,
    hits,
  }
}

function onInput(): void {
  if (inputError.value) inputError.value = ''
}

function onEnter(event: KeyboardEvent): void {
  if (event.isComposing || composing.value || event.keyCode === 229) return
  event.preventDefault()
  void submitSearch()
}

function onFormSubmit(): void {
  if (composing.value) return
  void submitSearch()
}

function clearQuery(): void {
  query.value = ''
  inputError.value = ''
  queryInputEl.value?.focus()
}

function focusInput(): void {
  queryInputEl.value?.focus()
}

function useExample(text: string): void {
  query.value = text
  inputError.value = ''
  void submitSearch()
}

function tryMode(next: SearchMode): void {
  if (!modeAvailability.value[next]?.enabled) return
  mode.value = next
  void submitSearch()
}

function resetSearchState(): void {
  searchSeq += 1
  searchController?.abort()
  searchController = null
  searchState.value = 'idle'
  result.value = null
  searchError.value = null
  submittedQuery.value = ''
  inputError.value = ''
  clearSelectionForNewSearch()
}

async function submitSearch(): Promise<void> {
  if (composing.value) return
  if (phase.value !== 'ready') {
    inputError.value = '视频索引尚未就绪，暂时无法检索。'
    return
  }
  const trimmed = query.value.trim()
  if (!trimmed) {
    inputError.value = '请输入问题或关键词后再检索。'
    void nextTick(() => queryInputEl.value?.focus())
    return
  }
  if (trimmed.length > 200) {
    inputError.value = '问题不能超过 200 个字符，请精简后再试。'
    return
  }
  if (!modeAvailability.value[mode.value]?.enabled) {
    ensureModeAvailable()
    inputError.value = '当前模式不可用，已切换到可用模式，请再次提交。'
    return
  }
  inputError.value = ''
  searchController?.abort()
  const controller = new AbortController()
  searchController = controller
  const seq = ++searchSeq
  const requestQuery = trimmed
  const requestMode = mode.value
  const requestTopK = topK.value
  const requestRev = activeRev.value

  clearSelectionForNewSearch()
  submittedQuery.value = requestQuery
  evaluatedMode.value = requestMode
  searchError.value = null
  result.value = null
  searchState.value = 'loading'

  const payload: SearchRequest = {
    query: requestQuery,
    mode: requestMode,
    top_k: requestTopK,
  }
  if (requestRev) payload.rev = requestRev

  try {
    const res = await searchVideo(props.id, payload, controller.signal)
    if (disposed || seq !== searchSeq) return
    result.value = normalizeSearchResult(res)
    evaluatedMode.value = result.value.mode
    searchState.value = 'done'
  } catch (err) {
    if (disposed || seq !== searchSeq) return
    if (isAbortError(err) || controller.signal.aborted) return
    searchError.value = errorInfo(err)
    searchState.value = 'error'
  } finally {
    if (searchController === controller) searchController = null
  }
}

/* ============================== 播放器 / 时间轴 / 跳转 ============================== */

const videoEl = ref<HTMLVideoElement | null>(null)
const playerPanelEl = ref<HTMLElement | null>(null)
const framesListEl = ref<HTMLElement | null>(null)
const activeTab = ref<'transcript' | 'frames'>('transcript')
const currentMs = ref(0)
const mediaError = ref(false)
const selectedKey = ref<string | null>(null)
const selectedHit = ref<Hit | null>(null)
const brokenFrames = reactive<Record<string, boolean>>({})
const seekFeedback = ref<{ kind: 'info' | 'success' | 'warn' | 'error'; text: string } | null>(null)

interface PendingSeek {
  token: number
  targetMs: number
  expectedMs: number
  hitKey: string | null
  play: boolean
  corrected: boolean
  label: string
}

let seekToken = 0
let seekTimeout: number | null = null
let pendingSeek: PendingSeek | null = null

const utterances = computed<Utterance[]>(() => timeline.value?.utterances ?? [])
const frames = computed<Frame[]>(() => timeline.value?.frames ?? [])

function findActiveIndex<T>(
  items: T[],
  ms: number,
  getStart: (item: T) => number,
  getEnd: (item: T) => number,
): number {
  let low = 0
  let high = items.length - 1
  let best = -1
  while (low <= high) {
    const mid = (low + high) >> 1
    if (getStart(items[mid]) <= ms) {
      best = mid
      low = mid + 1
    } else {
      high = mid - 1
    }
  }
  if (best >= 0 && ms < getEnd(items[best])) return best
  return -1
}

const activeUtteranceIndex = computed(() =>
  findActiveIndex(
    utterances.value,
    currentMs.value,
    (item) => item.start_ms,
    (item) => item.end_ms,
  ),
)
const activeFrameIndex = computed(() =>
  findActiveIndex(
    frames.value,
    currentMs.value,
    (item) => item.pts_ms,
    (item) => item.end_ms,
  ),
)

const asrEvidenceRanks = computed<Record<string, number[]>>(() => {
  const map: Record<string, number[]> = {}
  resultHits.value.forEach((hit, index) => {
    if (hit.source === 'asr') {
      ;(map[hit.unit_id] ??= []).push(index + 1)
    }
  })
  return map
})

const frameEvidenceRanks = computed<Record<string, number[]>>(() => {
  const map: Record<string, number[]> = {}
  resultHits.value.forEach((hit, index) => {
    if (hit.source === 'ocr' && hit.frame_id) {
      ;(map[hit.frame_id] ??= []).push(index + 1)
    }
  })
  return map
})

const selectedFrameId = computed(() =>
  selectedHit.value?.source === 'ocr' ? selectedHit.value.frame_id : null,
)

function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function clearSeekTimeout(): void {
  if (seekTimeout !== null) {
    window.clearTimeout(seekTimeout)
    seekTimeout = null
  }
}

function clearSelectionForNewSearch(): void {
  selectedKey.value = null
  selectedHit.value = null
  pendingSeek = null
  seekToken += 1
  clearSeekTimeout()
  seekFeedback.value = null
}

function frameSrc(frame: Frame): string {
  if (frame.image_url) return frame.image_url
  if (activeRev.value) return frameImageUrl(props.id, frame.frame_id, activeRev.value)
  return ''
}

function feedbackIcon(kind: string): string {
  switch (kind) {
    case 'success':
      return 'check-circle'
    case 'warn':
      return 'alert-circle'
    case 'error':
      return 'alert-triangle'
    default:
      return 'info'
  }
}

function ensurePlayerVisible(): void {
  const el = videoEl.value
  if (!el) return
  const rect = el.getBoundingClientRect()
  const topbar = 66
  const viewportHeight = window.innerHeight || document.documentElement.clientHeight
  if (rect.top >= topbar && rect.bottom <= viewportHeight) return
  const panel = playerPanelEl.value ?? el
  const targetTop = panel.getBoundingClientRect().top + window.scrollY - topbar
  window.scrollTo({
    top: Math.max(0, targetTop),
    behavior: prefersReducedMotion() ? 'auto' : 'smooth',
  })
}

function selectHit(hit: Hit): void {
  const key = hitKey(hit)
  selectedKey.value = key
  selectedHit.value = hit
  ensurePlayerVisible()
  if (hit.source === 'ocr' && hit.frame_id) {
    activeTab.value = 'frames'
    void nextTick(() => {
      // 只滚动「关键画面」列表自身，不调用 scrollIntoView 以免连带滚动整页、把播放器顶出视口。
      const container = framesListEl.value
      const target = container?.querySelector<HTMLElement>('[data-evidence-selected="true"]')
      if (!container || !target) return
      const containerRect = container.getBoundingClientRect()
      const targetRect = target.getBoundingClientRect()
      if (targetRect.top < containerRect.top || targetRect.bottom > containerRect.bottom) {
        container.scrollTo({
          top: Math.max(0, container.scrollTop + targetRect.top - containerRect.top - 8),
          behavior: prefersReducedMotion() ? 'auto' : 'smooth',
        })
      }
    })
  }
  const hitIndex = resultHits.value.indexOf(hit)
  beginSeek(hit.seek_ms, {
    hitKey: key,
    play: true,
    label: hitIndex >= 0 ? `证据 #${hitIndex + 1}` : '证据',
  })
}

function seekFromTimeline(ms: number, label: string): void {
  beginSeek(ms, { hitKey: null, play: true, label })
}

function onUtteranceClick(item: Utterance): void {
  seekFromTimeline(item.start_ms, '字幕')
}

function onFrameClick(frame: Frame): void {
  seekFromTimeline(frame.pts_ms, '关键画面')
}

function setSeekTimeout(ms: number, token: number, message: string): void {
  clearSeekTimeout()
  seekTimeout = window.setTimeout(() => {
    seekTimeout = null
    if (!pendingSeek || pendingSeek.token !== token || token !== seekToken) return
    pendingSeek = null
    seekFeedback.value = { kind: 'warn', text: message }
  }, ms)
}

function resolveDurationMs(media: HTMLVideoElement): number {
  if (Number.isFinite(media.duration) && media.duration > 0) return media.duration * 1000
  return video.value?.duration_ms ?? 0
}

function applyPendingSeek(waitForMetadata: boolean): void {
  const pending = pendingSeek
  const media = videoEl.value
  if (!pending || !media) return
  const durationMs = resolveDurationMs(media)
  pending.expectedMs =
    durationMs > 0 ? Math.min(pending.targetMs, Math.max(0, durationMs)) : pending.targetMs

  if (waitForMetadata && media.readyState < 1) {
    seekFeedback.value = {
      kind: 'info',
      text: `视频元数据尚未就绪，加载完成后将定位到${pending.label ? ` ${pending.label}` : ''} ${fmtTimePrecise(pending.expectedMs)}…`,
    }
    setSeekTimeout(8000, pending.token, '等待视频元数据超时，请检查视频能否正常播放后重试。')
    return
  }

  const beforeMs = Math.max(0, Math.round(media.currentTime * 1000))
  try {
    media.currentTime = pending.expectedMs / 1000
  } catch {
    pendingSeek = null
    clearSeekTimeout()
    seekFeedback.value = {
      kind: 'error',
      text: '无法设置播放位置：视频可能尚未加载完成，请稍后重试。',
    }
    return
  }
  // 目标就是当前位置时浏览器不一定会再发 seeked；直接完成，避免“定位超时”的假警告。
  if (Math.abs(beforeMs - pending.expectedMs) <= 20) {
    onSeeked()
    return
  }
  setSeekTimeout(
    5000,
    pending.token,
    '等待 seeked 事件超时：已保留当前播放位置，请拖动进度条或重试。',
  )
}

function beginSeek(ms: number, options: { hitKey: string | null; play: boolean; label: string }): void {
  const media = videoEl.value
  if (!media) return
  clearSeekTimeout()
  seekToken += 1
  const token = seekToken
  const targetMs = Math.max(0, Math.round(Number.isFinite(ms) ? ms : 0))
  pendingSeek = {
    token,
    targetMs,
    expectedMs: targetMs,
    hitKey: options.hitKey,
    play: options.play,
    corrected: false,
    label: options.label,
  }
  seekFeedback.value = {
    kind: 'info',
    text: `正在定位到${options.label ? ` ${options.label}` : ''} ${fmtTimePrecise(targetMs)}…`,
  }
  applyPendingSeek(true)
}

/** 从讲义/助教深链进入时，等视频与检索结果就绪后定位到目标时间；不使用自动播放。 */
function applyInitialSeek(attempt = 0): void {
  if (!initialSeekPending || initialSeekMs === null || phase.value !== 'ready') return
  if (!videoEl.value) {
    if (attempt < 20) window.setTimeout(() => applyInitialSeek(attempt + 1), 50)
    return
  }
  initialSeekPending = false
  beginSeek(initialSeekMs, { hitKey: null, play: initialSeekPlay, label: initialSeekLabel })
}

async function attemptPlay(baseText: string, withinTolerance: boolean): Promise<void> {
  const media = videoEl.value
  if (!media) return
  const token = seekToken
  try {
    await media.play()
    if (disposed || token !== seekToken || pendingSeek !== null) return
    seekFeedback.value = {
      kind: withinTolerance ? 'success' : 'warn',
      text: `${baseText} · ${withinTolerance ? '已开始播放' : '已尝试从当前位置播放'}`,
    }
  } catch (err) {
    if (disposed || token !== seekToken) return
    if (isAbortError(err)) return
    seekFeedback.value = {
      kind: 'warn',
      text: `${baseText}；浏览器阻止了自动播放，已保留该位置。请点击播放器上的播放按钮继续。`,
    }
  }
}

function onLoadedMetadata(): void {
  if (pendingSeek) applyPendingSeek(false)
}

function onMediaLoaded(): void {
  mediaError.value = false
}

function onTimeUpdate(): void {
  const media = videoEl.value
  if (!media) return
  // 只读取位置用于高亮；绝不在 timeupdate 里写 currentTime。
  currentMs.value = Math.max(0, Math.round(media.currentTime * 1000))
}

function onMediaError(): void {
  mediaError.value = true
  pendingSeek = null
  clearSeekTimeout()
  seekToken += 1
  seekFeedback.value = {
    kind: 'error',
    text: '视频加载失败，无法播放或定位。请返回视频库检查视频状态，或刷新页面重试。',
  }
}

function onSeeked(): void {
  const pending = pendingSeek
  const media = videoEl.value
  if (!pending || !media) return
  if (pending.token !== seekToken) return
  clearSeekTimeout()

  const actualMs = Math.max(0, Math.round(media.currentTime * 1000))
  const diffMs = Math.abs(actualMs - pending.expectedMs)

  // 误差超过 1 秒：允许一次自动校正，然后重新等待 seeked 校验。
  if (diffMs > 1000 && !pending.corrected) {
    pending.corrected = true
    pending.token = ++seekToken
    seekFeedback.value = {
      kind: 'info',
      text: `定位偏差 ${Math.round(diffMs)} ms，正在重新校准到 ${fmtTimePrecise(pending.expectedMs)}…`,
    }
    try {
      media.currentTime = pending.expectedMs / 1000
    } catch {
      /* 交给超时提示 */
    }
    setSeekTimeout(4000, pending.token, '重新定位超时：已保留当前播放位置，请手动跳转。')
    return
  }

  pendingSeek = null
  const withinTolerance = diffMs <= 1000
  const where = pending.label ? ` ${pending.label}` : ''
  let baseText: string
  if (pending.hitKey) {
    baseText = withinTolerance
      ? `已定位到${where} ${fmtTimePrecise(actualMs)}（目标 ${fmtTimePrecise(pending.expectedMs)}，误差 ${Math.round(diffMs)} ms）`
      : `已跳到 ${fmtTimePrecise(actualMs)}，但与目标 ${fmtTimePrecise(pending.expectedMs)} 相差 ${Math.round(diffMs)} ms（超过 1 秒容忍），请手动核对位置`
  } else {
    baseText = withinTolerance
      ? `已定位到${where} ${fmtTimePrecise(actualMs)}`
      : `已定位到${where} ${fmtTimePrecise(actualMs)}（目标 ${fmtTimePrecise(pending.expectedMs)}，偏差 ${Math.round(diffMs)} ms）`
  }

  if (pending.play) {
    void attemptPlay(baseText, withinTolerance)
  } else {
    seekFeedback.value = { kind: withinTolerance ? 'success' : 'warn', text: baseText }
  }
}

/* ============================== 生命周期 ============================== */

onMounted(() => {
  void bootstrap()
})

onBeforeUnmount(() => {
  disposed = true
  stopPolling()
  searchController?.abort()
  searchController = null
  clearSeekTimeout()
  seekToken += 1
  pendingSeek = null
})
</script>

<template>
  <div class="page-shell watch-page">
    <!-- 初次载入 -->
    <div v-if="phase === 'loading' && !video" class="watch-loading" aria-busy="true">
      <span class="sr-only" role="status">正在载入视频工作台…</span>
      <div class="skeleton" style="height: 30px; width: 46%; margin-bottom: 16px"></div>
      <div class="watch-loading-grid" aria-hidden="true">
        <div class="skeleton" style="aspect-ratio: 16 / 9; border-radius: 20px"></div>
        <div>
          <div class="skeleton" style="height: 250px; border-radius: 18px"></div>
          <div class="skeleton" style="height: 180px; border-radius: 16px; margin-top: 14px"></div>
        </div>
      </div>
    </div>

    <template v-else>
      <!-- 标题 / 元信息 -->
      <header v-if="video" class="watch-head">
        <div class="watch-head-left">
          <router-link to="/" class="back-btn" aria-label="返回视频库" title="返回视频库">
            <Icon name="arrow-left" :size="18" />
          </router-link>
          <div class="watch-title-block">
            <div class="watch-title-row">
              <h1>{{ video.name }}</h1>
              <span v-if="phase === 'ready'" class="badge badge-ok">
                <span class="status-dot" aria-hidden="true"></span>已就绪
              </span>
              <span v-else-if="phase === 'processing'" class="badge badge-info">
                <span class="mini-pulse" aria-hidden="true"></span>解析中
              </span>
              <span
                v-else-if="phase === 'failed'"
                class="badge"
                :class="`badge-${stateMeta.tone}`"
              >
                {{ stateMeta.label }}
              </span>
              <span v-else-if="phase === 'error'" class="badge badge-danger">加载异常</span>
              <span v-else class="badge badge-info">载入中</span>
            </div>
            <div class="watch-meta">
              <span v-if="video.duration_ms > 0">{{ fmtTime(video.duration_ms) }}</span>
              <template v-if="phase === 'ready'">
                <span v-for="ch in channels" :key="ch" class="channel-meta">
                  {{ CHANNEL_META[ch].label }}
                </span>
                <span v-if="!channels.length" class="meta-muted">未识别到可用通道</span>
              </template>
              <span v-else-if="phase === 'failed' && job" class="code-chip">{{ job.error_code || 'UNKNOWN' }}</span>
            </div>
          </div>
        </div>
        <div v-if="phase === 'ready' && video" class="watch-head-right">
          <router-link
            :to="`/handout/${encodeURIComponent(video.id)}`"
            class="btn btn-secondary btn-sm"
            :title="`把《${video.name}》变成可下载的配套讲义`"
          >
            <Icon name="list" :size="14" />
            配套讲义
          </router-link>
        </div>
      </header>

      <!-- 就绪：两列工作台 -->
      <div v-if="phase === 'ready' && video" class="watch-grid">
        <!-- 左列：播放器 + 时间轴 -->
        <section class="left-col" aria-label="视频与原始时间轴">
          <div ref="playerPanelEl" class="player-panel card">
            <div class="player-shell">
              <video
                ref="videoEl"
                class="player-video"
                :src="videoSrc"
                controls
                playsinline
                preload="metadata"
                @loadedmetadata="onLoadedMetadata"
                @loadeddata="onMediaLoaded"
                @timeupdate="onTimeUpdate"
                @seeked="onSeeked"
                @error="onMediaError"
              ></video>
              <div v-if="mediaError" class="player-error-overlay" role="alert">
                <Icon name="alert-triangle" :size="26" />
                <p class="player-error-title">视频加载失败</p>
                <p class="player-error-sub">请返回视频库检查该视频的状态，或刷新页面重试。</p>
              </div>
            </div>

            <div
              v-if="seekFeedback"
              class="seek-feedback"
              :class="`is-${seekFeedback.kind}`"
              role="status"
              aria-live="polite"
            >
              <Icon :name="feedbackIcon(seekFeedback.kind)" :size="15" />
              <span>{{ seekFeedback.text }}</span>
            </div>

            <div v-if="resultHits.length" class="anchor-strip">
              <span class="anchor-strip-label">定位</span>
              <div class="anchor-chips">
                <button
                  v-for="(hit, index) in resultHits"
                  :key="hitKey(hit) + ':' + index"
                  type="button"
                  class="anchor-chip"
                  :class="[`anchor-${hit.source}`, { 'is-selected': selectedKey === hitKey(hit) }]"
                  :title="`跳到证据 #${index + 1}：${fmtTimePrecise(hit.anchor_ms)}（${CHANNEL_META[hit.source]?.full ?? hit.source}）`"
                  @click="selectHit(hit)"
                >
                  <span class="anchor-dot" aria-hidden="true"></span>
                  <span class="anchor-rank num">#{{ index + 1 }}</span>
                  <span class="anchor-time num">{{ fmtTimePrecise(hit.anchor_ms) }}</span>
                  <span class="anchor-src">{{ CHANNEL_META[hit.source]?.label ?? hit.source }}</span>
                </button>
              </div>
            </div>

            <div class="timeline-tabs" role="tablist" aria-label="原始时间轴">
              <button
                id="tab-transcript"
                type="button"
                role="tab"
                class="tab-btn"
                :class="{ 'is-active': activeTab === 'transcript' }"
                :aria-selected="activeTab === 'transcript'"
                aria-controls="panel-transcript"
                @click="activeTab = 'transcript'"
              >
                字幕
                <span class="tab-count num">{{ utterances.length }}</span>
              </button>
              <button
                id="tab-frames"
                type="button"
                role="tab"
                class="tab-btn"
                :class="{ 'is-active': activeTab === 'frames' }"
                :aria-selected="activeTab === 'frames'"
                aria-controls="panel-frames"
                @click="activeTab = 'frames'"
              >
                关键画面
                <span class="tab-count num">{{ frames.length }}</span>
              </button>
              <span class="timeline-current num">
                <Icon name="clock" :size="13" />
                当前 {{ fmtTimePrecise(currentMs) }}
              </span>
            </div>

            <div
              v-if="activeTab === 'transcript'"
              id="panel-transcript"
              class="timeline-panel"
              role="tabpanel"
              aria-labelledby="tab-transcript"
            >
              <p v-if="!utterances.length" class="timeline-empty">
                <Icon name="captions" :size="18" />
                <span>本视频没有可用的语音转写字幕。</span>
              </p>
              <ol v-else class="utterance-list">
                <li v-for="(item, index) in utterances" :key="item.unit_id">
                  <button
                    type="button"
                    class="utterance-item"
                    :class="{ 'is-current': activeUtteranceIndex === index }"
                    :aria-current="activeUtteranceIndex === index ? 'true' : undefined"
                    :title="`跳到 ${fmtTimePrecise(item.start_ms)}`"
                    @click="onUtteranceClick(item)"
                  >
                    <span class="u-time num">{{ fmtTime(item.start_ms) }}</span>
                    <span class="u-body">
                      <span class="u-text">{{ item.text }}</span>
                      <span v-if="asrEvidenceRanks[item.unit_id]?.length" class="ev-tag">
                        <Icon name="target" :size="11" />
                        证据 {{ asrEvidenceRanks[item.unit_id].join('、') }}
                      </span>
                    </span>
                    <span v-if="activeUtteranceIndex === index" class="now-tag">当前</span>
                  </button>
                </li>
              </ol>
            </div>

            <div
              v-else
              id="panel-frames"
              class="timeline-panel"
              role="tabpanel"
              aria-labelledby="tab-frames"
            >
              <p v-if="!frames.length" class="timeline-empty">
                <Icon name="screen" :size="18" />
                <span>未提取到关键画面。</span>
              </p>
              <div v-else ref="framesListEl" class="frame-list">
                <button
                  v-for="(item, index) in frames"
                  :key="item.frame_id"
                  type="button"
                  class="frame-item"
                  :class="{
                    'is-current': activeFrameIndex === index,
                    'is-evidence-selected': selectedFrameId === item.frame_id,
                  }"
                  :data-evidence-selected="selectedFrameId === item.frame_id ? 'true' : undefined"
                  :aria-current="activeFrameIndex === index ? 'true' : undefined"
                  :title="`跳到 ${fmtTimePrecise(item.pts_ms)}`"
                  @click="onFrameClick(item)"
                >
                  <span class="frame-thumb">
                    <img
                      v-if="!brokenFrames[item.frame_id] && frameSrc(item)"
                      :src="frameSrc(item)"
                      :alt="`关键帧 ${fmtTime(item.pts_ms)}：${tidyOcrText(item.ocr_text) || '无画面文字'}`"
                      loading="lazy"
                      decoding="async"
                      @error="brokenFrames[item.frame_id] = true"
                    />
                    <span v-else class="frame-thumb-fallback">
                      <Icon name="image" :size="20" />
                      画面不可用
                    </span>
                    <span class="frame-time num">
                      <Icon name="play" :size="10" />
                      {{ fmtTime(item.pts_ms) }}
                    </span>
                  </span>
                  <span class="frame-body">
                    <span class="frame-ocr" :class="{ 'is-empty': !tidyOcrText(item.ocr_text) }">
                      {{ tidyOcrText(item.ocr_text) || '（该帧未识别到文字）' }}
                    </span>
                    <span v-if="frameEvidenceRanks[item.frame_id]?.length" class="ev-tag">
                      <Icon name="target" :size="11" />
                      证据 {{ frameEvidenceRanks[item.frame_id].join('、') }}
                    </span>
                  </span>
                </button>
              </div>
            </div>
          </div>
        </section>

        <!-- 右列：提问 + 证据卡 -->
        <section class="right-col" aria-label="证据检索">
          <section class="search-panel card" aria-labelledby="search-title">
            <div class="search-panel-head">
              <h2 id="search-title">用一句话找到它</h2>
            </div>

            <form class="search-form" @submit.prevent="onFormSubmit">
              <div class="query-field" :class="{ 'has-error': Boolean(inputError) }">
                <Icon name="search" :size="18" class="query-icon" />
                <input
                  ref="queryInputEl"
                  v-model="query"
                  type="text"
                  class="query-input"
                  placeholder="为什么训练变好了，新数据却更差"
                  maxlength="200"
                  autocomplete="off"
                  autocapitalize="off"
                  spellcheck="false"
                  enterkeyhint="search"
                  aria-label="提问或关键词"
                  :aria-invalid="inputError ? 'true' : undefined"
                  :aria-describedby="inputError ? 'query-help' : undefined"
                  @keydown.enter="onEnter"
                  @compositionstart="composing = true"
                  @compositionend="composing = false"
                  @input="onInput"
                />
                <button
                  v-if="query"
                  type="button"
                  class="query-clear"
                  aria-label="清空输入"
                  title="清空输入"
                  @click="clearQuery"
                >
                  <Icon name="x" :size="14" />
                </button>
              </div>
              <button
                type="submit"
                class="btn btn-primary search-submit"
                :aria-busy="searching ? 'true' : 'false'"
              >
                <span v-if="searching" class="spinner" aria-hidden="true"></span>
                <Icon v-else name="search" :size="15" />
                {{ searching ? '检索中…' : '检索' }}
              </button>
            </form>
            <p v-if="inputError" id="query-help" class="field-error" role="alert">
              <Icon name="alert-circle" :size="13" />
              <span>{{ inputError }}</span>
            </p>

            <div class="mode-block">
              <div class="mode-grid" role="radiogroup" aria-label="检索模式">
                <button
                  v-for="option in modeOptions"
                  :key="option.mode"
                  type="button"
                  role="radio"
                  class="mode-btn"
                  :class="{ 'is-active': mode === option.mode, 'is-disabled': !option.enabled }"
                  :aria-checked="mode === option.mode"
                  :disabled="!option.enabled"
                  :title="option.enabled ? option.desc : `不可用：${option.reason}`"
                  @click="chooseMode(option.mode)"
                >
                  <span class="mode-btn-top">
                    <span class="mode-btn-label">{{ option.label }}</span>
                    <span v-if="mode === option.mode" class="mode-check" aria-hidden="true">
                      <Icon name="check" :size="11" :stroke-width="2.6" />
                    </span>
                  </span>
                </button>
              </div>
              <p v-if="channelNotice" class="mode-note">
                <Icon name="info" :size="13" />
                <span>{{ channelNotice }}</span>
              </p>
            </div>

            <div class="search-foot">
              <label class="topk-field" for="topk-select">显示结果</label>
              <select id="topk-select" v-model.number="topK" class="topk-select">
                <option v-for="k in topKOptions" :key="k" :value="k">{{ k }} 条</option>
              </select>
            </div>
          </section>

          <section class="results-section" aria-label="检索结果">
            <!-- 未检索 -->
            <div v-if="searchState === 'idle'" class="results-idle">
              <div class="idle-body">
                <h3>从一句话开始</h3>
                <p>输入你记得的那句话，或课件上出现的词，剩下的交给证据。</p>
                <div class="example-row">
                  <span class="example-cap">试试</span>
                  <button
                    v-for="example in exampleQueries"
                    :key="example"
                    type="button"
                    class="example-chip"
                    @click="useExample(example)"
                  >
                    {{ example }}
                  </button>
                </div>
              </div>
            </div>

            <!-- 检索中 -->
            <template v-else-if="searchState === 'loading'">
              <div class="results-head">
                <div class="results-head-row">
                  <h2>正在检索…</h2>
                  <span class="result-status tone-info"><span class="spinner" aria-hidden="true"></span>分析证据中</span>
                </div>
                <p class="results-query" :title="submittedQuery">“{{ submittedQuery }}”</p>
                <div class="result-facts">
                  <span class="fact-chip">正在按「{{ modeLabel(evaluatedMode) }}」检索并排序</span>
                </div>
              </div>
              <div class="result-loading" aria-hidden="true">
                <div v-for="n in Math.min(topK, 3)" :key="n" class="skeleton-result">
                  <div class="skeleton" style="height: 18px; width: 36%"></div>
                  <div class="skeleton" style="height: 16px; width: 92%; margin-top: 13px"></div>
                  <div class="skeleton" style="height: 16px; width: 66%; margin-top: 7px"></div>
                  <div class="skeleton" style="height: 42px; width: 100%; margin-top: 13px"></div>
                </div>
              </div>
              <p class="sr-only" role="status">正在检索「{{ submittedQuery }}」…</p>
            </template>

            <!-- 请求失败 -->
            <div v-else-if="searchState === 'error' && searchError" class="search-error card">
              <span class="search-error-icon"><Icon name="alert-triangle" :size="25" /></span>
              <h3>检索没有完成</h3>
              <p class="search-error-msg">{{ searchError.message }}</p>
              <div class="search-error-tags">
                <span class="code-chip">{{ searchError.code }}</span>
                <span v-if="searchError.status" class="chip">HTTP {{ searchError.status }}</span>
              </div>
              <p v-if="searchErrorHint(searchError.code)" class="search-error-hint">
                <Icon name="info" :size="13" />
                <span>{{ searchErrorHint(searchError.code) }}</span>
              </p>
              <div class="search-error-actions">
                <button type="button" class="btn btn-primary btn-sm" @click="submitSearch">
                  <Icon name="refresh" :size="14" />
                  重试检索
                </button>
                <button type="button" class="btn btn-ghost btn-sm" @click="focusInput">
                  修改问题
                </button>
              </div>
            </div>

            <!-- 请求成功 -->
            <template v-else-if="searchState === 'done' && result">
              <div class="results-head">
                <div class="results-head-row">
                  <h2>找到的证据</h2>
                  <span
                    class="result-status"
                    :class="`tone-${statusInfo.tone}`"
                    :title="statusInfo.note"
                  >
                    <Icon :name="statusInfo.icon" :size="14" />
                    {{ statusInfo.label }}
                  </span>
                </div>
                <p class="results-query" :title="submittedQuery">“{{ submittedQuery }}”</p>
              </div>

              <div v-if="result.status === 'weak'" class="banner banner-warn weak-banner" role="note">
                <Icon name="alert-circle" :size="17" />
                <div class="banner-body">
                  <p class="banner-title">弱证据 · 请核对原文</p>
                  <p>未达到「证据充分」标准，以下仅为候选，请回看原片核实。</p>
                </div>
              </div>

              <div v-if="!result.hits.length" class="empty-result card">
                <span class="empty-result-icon"><Icon name="search-x" :size="28" /></span>
                <h3>没有找到证据</h3>
                <p class="empty-result-msg">
                  可以换个说法或切换模式再试。
                  {{ result.status === 'weak' ? '当前状态为弱证据，但没有返回可展示的候选片段。' : '' }}
                </p>
                <ul class="empty-tips">
                  <li><Icon name="check" :size="13" />用更短、更具体的关键词，或换一种表述</li>
                  <li><Icon name="check" :size="13" />切换到「语音+画面」或「关键词」等其它模式</li>
                  <li><Icon name="check" :size="13" />试试课件画面上出现的原词（如术语英文名）</li>
                </ul>
                <div v-if="alternativeModes.length" class="empty-actions">
                  <button
                    v-for="option in alternativeModes"
                    :key="option.mode"
                    type="button"
                    class="btn btn-secondary btn-sm"
                    @click="tryMode(option.mode)"
                  >
                    <Icon :name="option.icon" :size="14" />
                    改用{{ option.label }}重试
                  </button>
                </div>
              </div>

              <div v-else class="evidence-list">
                <EvidenceCard
                  v-for="(hit, index) in result.hits"
                  :key="hitKey(hit) + ':' + index"
                  :hit="hit"
                  :index="index"
                  :video-id="props.id"
                  :rev="result.rev || activeRev"
                  :selected="selectedKey === hitKey(hit)"
                  :status="result.status"
                  @select="selectHit"
                />
              </div>

              <p v-if="result.hits.length" class="results-foot-note">
                <span>相似度只用于排序，不是正确概率。请以原片为准核对。</span>
              </p>
            </template>
          </section>
        </section>
      </div>

      <!-- 解析中 -->
      <div v-else-if="phase === 'processing' && job" class="watch-state-wrap">
        <section class="process-card card" aria-live="polite">
          <div class="process-top">
            <span class="process-icon"><span class="spinner spinner-lg" aria-hidden="true"></span></span>
            <div>
              <h2>{{ job.state === 'queued' ? '排队中' : '视频正在本机解析…' }}</h2>
              <p class="process-desc">解析完成后会自动进入工作台，无需刷新；也可以先回视频库，稍后再来。</p>
            </div>
          </div>

          <div class="process-facts">
            <div class="process-fact">
              <span class="pf-key">解析阶段</span>
              <span class="pf-val">
                {{ stageMeta ? `正在${stageMeta.label}` : job.state === 'queued' ? '排队中' : '解析中' }}
                <span v-if="stageMeta" class="code-chip">{{ stageMeta.code }}</span>
              </span>
            </div>
            <div class="process-fact">
              <span class="pf-key">{{ job.state === 'queued' ? '已等待' : '已用时间' }}</span>
              <span class="pf-val num">{{ fmtTime(job.elapsed_ms) }}</span>
            </div>
            <div class="process-fact">
              <span class="pf-key">任务状态</span>
              <span class="pf-val"><span class="badge badge-info">{{ stateMeta.label }}</span></span>
            </div>
          </div>

          <div class="process-track" role="progressbar" aria-label="解析进行中，不显示百分比">
            <span></span>
          </div>
          <ul v-if="warnings.length" class="watch-warn-list">
            <li v-for="(warning, index) in warnings" :key="index">
              <Icon name="info" :size="12" /><span>{{ warning }}</span>
            </li>
          </ul>
          <p v-if="pollError" class="poll-inline">
            <Icon name="alert-circle" :size="13" />
            <span>状态刷新暂时失败，正在自动重试：{{ pollError }}</span>
          </p>

          <div class="state-actions-row">
            <router-link to="/" class="btn btn-secondary btn-sm">
              <Icon name="arrow-left" :size="14" />返回视频库
            </router-link>
            <button type="button" class="btn btn-ghost btn-sm" @click="reloadAll">
              <Icon name="refresh" :size="14" />手动刷新状态
            </button>
          </div>
        </section>
      </div>

      <!-- 解析失败 / 中断 -->
      <div v-else-if="phase === 'failed' && job" class="watch-state-wrap">
        <section class="process-card card fail-card">
          <div class="process-top">
            <span class="process-icon" :class="isInterrupted ? 'process-icon--warn' : 'process-icon--fail'">
              <Icon :name="isInterrupted ? 'alert-circle' : 'alert-triangle'" :size="28" />
            </span>
            <div>
              <h2>{{ isInterrupted ? '解析被中断了' : '这段视频没能完成解析' }}</h2>
              <p class="process-desc">查看原因后可重试；若文件本身有问题，请换一个可正常播放的 MP4。</p>
            </div>
          </div>

          <div class="fail-detail">
            <div class="fail-row">
              <span class="pf-key">错误码</span>
              <span><span class="code-chip">{{ job.error_code || 'UNKNOWN' }}</span></span>
            </div>
            <div class="fail-row">
              <span class="pf-key">说明</span>
              <span class="fail-message">{{ jobMessage }}</span>
            </div>
            <div v-if="warnings.length" class="fail-row">
              <span class="pf-key">警告</span>
              <ul class="watch-warn-list">
                <li v-for="(warning, index) in warnings" :key="index">
                  <Icon name="info" :size="12" /><span>{{ warning }}</span>
                </li>
              </ul>
            </div>
            <div v-if="job.retryable === false" class="fail-note">
              <Icon name="info" :size="13" />
              <span>该错误被标记为不可重试，重试按钮已禁用。</span>
            </div>
          </div>

          <div v-if="pageActionError" class="banner banner-danger fail-action-error" role="alert">
            <Icon name="alert-triangle" :size="16" />
            <div class="banner-body">{{ pageActionError }}</div>
          </div>

          <div class="state-actions-row">
            <button
              type="button"
              class="btn btn-primary"
              :disabled="retryDisabled"
              :title="job.retryable === false ? '该错误被标记为不可重试' : '重新提交解析任务'"
              @click="retryFromFailed"
            >
              <span v-if="retrying" class="spinner" aria-hidden="true"></span>
              <Icon v-else name="refresh" :size="16" />
              {{ retrying ? '正在重试…' : '重试解析' }}
            </button>
            <router-link to="/" class="btn btn-secondary">
              <Icon name="arrow-left" :size="15" />返回视频库
            </router-link>
            <button type="button" class="btn btn-ghost" @click="reloadAll">
              <Icon name="refresh" :size="15" />刷新状态
            </button>
          </div>
        </section>
      </div>

      <!-- 加载 / 时间轴失败 -->
      <div v-else class="watch-state-wrap">
        <section v-if="phase === 'error'" class="process-card card fail-card">
          <div class="process-top">
            <span class="process-icon process-icon--fail">
              <Icon name="alert-triangle" :size="28" />
            </span>
            <div>
              <h2>{{ pageError?.title || '加载失败' }}</h2>
              <p class="process-desc">{{ pageError?.message || '发生未知错误，请稍后重试。' }}</p>
            </div>
          </div>
          <div v-if="pageError" class="fail-detail">
            <div class="fail-row">
              <span class="pf-key">错误码</span>
              <span>
                <span class="code-chip">{{ pageError.code }}</span>
                <span v-if="pageError.status" class="chip fail-http">HTTP {{ pageError.status }}</span>
              </span>
            </div>
          </div>
          <div class="state-actions-row">
            <button type="button" class="btn btn-primary" @click="reloadAll">
              <Icon name="refresh" :size="16" />重新加载
            </button>
            <router-link to="/" class="btn btn-secondary">
              <Icon name="arrow-left" :size="15" />返回视频库
            </router-link>
          </div>
        </section>

        <section v-else class="process-card card">
          <div class="process-top">
            <span class="process-icon"><span class="spinner spinner-lg" aria-hidden="true"></span></span>
            <div>
              <h2>正在读取视频时间轴…</h2>
              <p class="process-desc">正在获取字幕与关键画面。</p>
            </div>
          </div>
        </section>
      </div>
    </template>
  </div>
</template>

<style scoped>
.watch-page {
  padding-top: 14px;
  padding-bottom: 44px;
}

/* ---------- 标题 ---------- */

.watch-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 13px;
  padding: 0 2px;
}

.watch-head-left {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  min-width: 0;
}

.watch-head-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: none;
  margin-top: 2px;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 34px;
  height: 34px;
  margin-top: 2px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: #fff;
  color: var(--ink-2);
  box-shadow: var(--shadow-xs);
  transition: border-color 0.18s ease, color 0.18s ease, background-color 0.18s ease;
}

.back-btn:hover {
  border-color: var(--primary-border);
  background: var(--primary-soft);
  color: var(--primary-strong);
}

.watch-title-block {
  min-width: 0;
}

.watch-title-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px 9px;
}

.watch-title-row h1 {
  font-size: clamp(20px, 2.15vw, 27px);
  font-weight: 800;
  line-height: 1.28;
  letter-spacing: -0.022em;
  overflow-wrap: anywhere;
}

.mini-pulse {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
  animation: ts-pulse 1.4s ease-in-out infinite;
}

.watch-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin-top: 4px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

.watch-meta > span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.channel-meta {
  color: var(--ink-2);
  font-weight: 600;
}

.meta-muted {
  color: var(--muted-2);
}

.watch-mode-tag {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  flex: none;
  padding: 5px 10px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.65);
  color: var(--muted);
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
}

/* ---------- 两列布局 ---------- */

.watch-grid {
  display: grid;
  grid-template-columns: minmax(0, 64fr) minmax(0, 36fr);
  gap: 20px;
  align-items: start;
}

.left-col,
.right-col {
  min-width: 0;
}

.right-col {
  display: flex;
  flex-direction: column;
  gap: 13px;
}

/* ---------- 播放器面板 ---------- */

.player-panel {
  overflow: hidden;
  border-radius: var(--radius-lg);
}

.player-shell {
  position: relative;
  background: #0b0d14;
}

.player-video {
  display: block;
  width: 100%;
  aspect-ratio: 16 / 9;
  background: #0b0d14;
  object-fit: contain;
}

.player-error-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 16px;
  background: rgba(11, 13, 20, 0.9);
  color: #fecaca;
  text-align: center;
}

.player-error-title {
  font-size: 15px;
  font-weight: 700;
}

.player-error-sub {
  max-width: 340px;
  color: #cbd5e1;
  font-size: 12.5px;
  line-height: 1.6;
}

.seek-feedback {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 8px 14px;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  font-size: 12.5px;
  line-height: 1.55;
  animation: ts-rise 0.18s ease both;
}

.seek-feedback > .app-icon {
  margin-top: 2px;
  flex: none;
}

.seek-feedback.is-info {
  background: var(--primary-soft);
  color: #3730a3;
  border-color: var(--primary-border);
}

.seek-feedback.is-success {
  background: var(--ok-soft);
  color: #166534;
  border-color: var(--ok-border);
}

.seek-feedback.is-warn {
  background: var(--warn-soft);
  color: #8a4b0a;
  border-color: var(--warn-border);
}

.seek-feedback.is-error {
  background: var(--danger-soft);
  color: #991b1b;
  border-color: var(--danger-border);
}

.anchor-strip {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 10px;
  padding: 9px 14px;
  border-bottom: 1px solid var(--border);
  background: linear-gradient(180deg, #fffbf3, #fffdf9);
}

.anchor-strip-label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex: none;
  color: var(--evidence-strong);
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.anchor-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  min-width: 0;
}

.anchor-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 26px;
  padding: 0 8px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: #fff;
  color: var(--ink-2);
  font-size: 11.5px;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
  transition: border-color 0.16s ease, background-color 0.16s ease, color 0.16s ease,
    box-shadow 0.16s ease;
}

.anchor-chip:hover {
  border-color: var(--evidence);
  background: #fff;
}

.anchor-chip.is-selected {
  border-color: var(--primary);
  background: var(--primary);
  color: #fff;
  box-shadow: 0 3px 10px rgba(79, 70, 229, 0.26);
}

.anchor-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex: none;
}

.anchor-asr .anchor-dot {
  background: var(--speech);
}

.anchor-ocr .anchor-dot {
  background: var(--evidence);
}

.anchor-chip.is-selected .anchor-dot {
  background: #fff;
}

.anchor-rank {
  font-family: var(--font-mono);
  font-size: 10.5px;
  opacity: 0.7;
}

.anchor-src {
  font-size: 10.5px;
  color: var(--muted);
}

.anchor-chip.is-selected .anchor-src {
  color: rgba(255, 255, 255, 0.82);
}

/* ---------- 时间轴选项卡 ---------- */

.timeline-tabs {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 7px 12px 0;
  border-top: 1px solid var(--border);
  background: #fff;
}

.tab-btn {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 38px;
  padding: 0 11px;
  border: 0;
  border-radius: 9px 9px 0 0;
  background: transparent;
  color: var(--muted);
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  transition: color 0.16s ease, background-color 0.16s ease;
}

.tab-btn:hover {
  color: var(--ink);
  background: var(--surface-2);
}

.tab-btn.is-active {
  color: var(--primary-strong);
}

.tab-btn.is-active::after {
  content: "";
  position: absolute;
  left: 10px;
  right: 10px;
  bottom: 0;
  height: 2.5px;
  border-radius: 3px 3px 0 0;
  background: var(--primary);
}

.tab-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 22px;
  height: 18px;
  padding: 0 5px;
  border-radius: 999px;
  background: var(--surface-3);
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 700;
}

.tab-btn.is-active .tab-count {
  background: var(--primary-soft);
  color: var(--primary-strong);
}

.timeline-current {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
  padding-right: 2px;
  color: var(--muted);
  font-size: 11.5px;
  white-space: nowrap;
}

.timeline-panel {
  padding: 8px 10px 12px;
  background: #fff;
}

.timeline-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  padding: 24px 12px;
  color: var(--muted);
  font-size: 13px;
  text-align: center;
}

.utterance-list {
  display: flex;
  flex-direction: column;
  gap: 1px;
  max-height: 342px;
  overflow-y: auto;
  padding-right: 2px;
}

.utterance-item {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  width: 100%;
  padding: 8px 9px;
  border: 1px solid transparent;
  border-radius: 10px;
  background: transparent;
  text-align: left;
  cursor: pointer;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.utterance-item:hover {
  background: var(--surface-2);
}

.utterance-item.is-current {
  background: #f2f3ff;
  border-color: var(--primary-border);
}

.u-time {
  flex: none;
  width: 42px;
  padding-top: 2px;
  color: var(--muted-2);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
}

.is-current .u-time {
  color: var(--primary-strong);
}

.u-body {
  flex: 1;
  min-width: 0;
}

.u-text {
  display: block;
  color: var(--ink-2);
  font-size: 13.5px;
  line-height: 1.66;
  overflow-wrap: anywhere;
}

.is-current .u-text {
  color: var(--ink);
  font-weight: 600;
}

.now-tag {
  flex: none;
  margin-top: 2px;
  padding: 1px 6px;
  border: 1px solid var(--primary-border);
  border-radius: 999px;
  background: #fff;
  color: var(--primary-strong);
  font-size: 10px;
  font-weight: 700;
  white-space: nowrap;
}

.ev-tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-top: 4px;
  padding: 1px 6px;
  border: 1px solid var(--evidence-border);
  border-radius: 999px;
  background: var(--evidence-soft);
  color: var(--evidence-strong);
  font-size: 10.5px;
  font-weight: 700;
  line-height: 1.5;
  white-space: nowrap;
}

.frame-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  max-height: 392px;
  overflow-y: auto;
  padding: 3px 3px 5px;
}

.frame-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
  padding: 6px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: #fff;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.16s ease, box-shadow 0.16s ease, background-color 0.16s ease;
}

.frame-item:hover {
  border-color: var(--border-strong);
  box-shadow: var(--shadow-sm);
}

.frame-item.is-current {
  border-color: var(--primary-border);
  background: #f6f6ff;
}

.frame-item.is-evidence-selected {
  border-color: var(--evidence);
  box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.35);
}

.frame-thumb {
  position: relative;
  display: block;
  width: 100%;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  border-radius: 8px;
  background: #11141d;
}

.frame-thumb img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.frame-thumb-fallback {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  width: 100%;
  height: 100%;
  background: var(--surface-2);
  color: var(--muted-2);
  font-size: 11px;
}

.frame-time {
  position: absolute;
  right: 5px;
  bottom: 5px;
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 1px 5px;
  border-radius: 5px;
  background: rgba(15, 23, 42, 0.78);
  color: #fff;
  font-size: 10.5px;
  font-weight: 600;
  line-height: 1.5;
}

.frame-body {
  display: block;
  padding: 1px 2px 2px;
}

.frame-ocr {
  display: -webkit-box;
  overflow: hidden;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  color: var(--ink-2);
  font-size: 12.5px;
  line-height: 1.55;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.frame-ocr.is-empty {
  color: var(--muted-2);
  font-style: italic;
  font-weight: 500;
}

/* ---------- 检索面板 ---------- */

.search-panel {
  padding: 14px 15px 12px;
  border-radius: 18px;
}

.search-panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}

.search-eyebrow {
  margin-bottom: 3px;
  font-size: 11px;
}

.search-panel-head h2 {
  font-size: 18px;
  font-weight: 800;
  letter-spacing: -0.015em;
}

.kbd-hint {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex: none;
  padding-top: 4px;
  color: var(--muted-2);
  font-size: 11.5px;
  white-space: nowrap;
}

kbd {
  display: inline-flex;
  align-items: center;
  height: 21px;
  padding: 0 6px;
  border: 1px solid var(--border-strong);
  border-bottom-width: 2px;
  border-radius: 6px;
  background: #fff;
  color: var(--ink-2);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 600;
}

.search-form {
  display: flex;
  align-items: stretch;
  gap: 7px;
}

.query-field {
  position: relative;
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
  height: 42px;
  border: 1.5px solid var(--border-strong);
  border-radius: 12px;
  background: #fff;
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.query-field:focus-within {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.13);
}

.query-field.has-error {
  border-color: var(--danger);
  box-shadow: 0 0 0 3px rgba(220, 38, 38, 0.1);
}

.query-icon {
  position: absolute;
  left: 11px;
  color: var(--muted-2);
  pointer-events: none;
}

.query-input {
  width: 100%;
  height: 100%;
  padding: 0 34px 0 34px;
  border: 0;
  border-radius: 12px;
  outline: none;
  background: transparent;
  color: var(--ink);
  font-size: 13.5px;
  font-weight: 500;
}

.query-input::placeholder {
  color: var(--muted-2);
  font-weight: 400;
}

.query-clear {
  position: absolute;
  right: 7px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--muted);
  transition: background-color 0.16s ease, color 0.16s ease;
}

.query-clear:hover {
  background: var(--surface-3);
  color: var(--ink);
}

.search-submit {
  flex: none;
  height: 42px;
  min-width: 108px;
  padding: 0 13px;
  border-radius: 12px;
  font-size: 13.5px;
}

.field-error {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 6px;
  color: var(--danger-strong);
  font-size: 12px;
  line-height: 1.5;
}

.field-error > .app-icon {
  margin-top: 2px;
  flex: none;
}

.mode-block {
  margin-top: 11px;
}

.mode-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 6px;
}

.field-label {
  font-size: 12px;
  font-weight: 700;
  color: var(--ink-2);
  letter-spacing: 0.02em;
  white-space: nowrap;
}

.mode-desc {
  overflow: hidden;
  color: var(--muted);
  font-size: 11.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
  text-align: right;
}

.mode-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6px;
}

.mode-btn {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 1px;
  min-width: 0;
  padding: 6px 8px 5px;
  border: 1.5px solid var(--border);
  border-radius: 11px;
  background: #fff;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.16s ease, background-color 0.16s ease, box-shadow 0.16s ease;
}

.mode-btn:hover:not(:disabled) {
  border-color: var(--primary-border);
  background: #fbfbff;
}

.mode-btn.is-active {
  border-color: var(--primary);
  background: var(--primary-soft);
  box-shadow: 0 0 0 2px rgba(79, 70, 229, 0.11);
}

.mode-btn:disabled,
.mode-btn.is-disabled {
  opacity: 0.52;
  cursor: not-allowed;
  background: var(--surface-2);
}

.mode-btn-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 3px;
  width: 100%;
}

.mode-btn-label {
  overflow: hidden;
  color: var(--ink-2);
  font-size: 12.5px;
  font-weight: 700;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mode-btn.is-active .mode-btn-label {
  color: var(--primary-strong);
}

.mode-btn-code {
  color: var(--muted-2);
  font-size: 10px;
  line-height: 1.5;
}

.mode-check {
  display: inline-flex;
  align-items: center;
  color: var(--primary);
  flex: none;
}

.mode-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 7px;
  color: var(--warn);
  font-size: 11.5px;
  line-height: 1.55;
}

.mode-note > .app-icon {
  margin-top: 2px;
  flex: none;
}

.search-foot {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 8px;
  margin-top: 10px;
  padding-top: 9px;
  border-top: 1px dashed var(--border);
}

.topk-field {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--muted);
  font-size: 12px;
  white-space: nowrap;
}

.topk-hint {
  color: var(--muted-2);
  font-size: 10px;
}

.topk-select {
  height: 28px;
  padding: 0 20px 0 8px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: #fff;
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}

.search-foot-hint {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
  color: var(--muted-2);
  font-size: 11.5px;
  white-space: nowrap;
}

/* ---------- 结果区 ---------- */

.results-section {
  min-height: 120px;
}

.results-head {
  margin: 2px 2px 10px;
}

.results-head-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 6px 8px;
}

.results-head h2 {
  font-size: 17px;
  font-weight: 800;
  letter-spacing: -0.015em;
}

.result-status {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 9px;
  border: 1px solid transparent;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  line-height: 1.45;
  white-space: nowrap;
}

.tone-ok {
  background: var(--ok-soft);
  border-color: var(--ok-border);
  color: var(--ok);
}

.tone-warn {
  background: var(--warn-soft);
  border-color: var(--warn-border);
  color: var(--warn);
}

.tone-neutral {
  background: var(--surface-3);
  border-color: var(--border);
  color: var(--ink-2);
}

.tone-info {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-strong);
}

.results-query {
  margin-top: 4px;
  overflow: hidden;
  color: var(--ink);
  font-size: 13.5px;
  font-weight: 600;
  line-height: 1.55;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.result-facts {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 5px;
  margin-top: 6px;
}

.fact-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 7px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--ink-2);
  font-size: 11.5px;
  line-height: 1.5;
  white-space: nowrap;
}

.fact-key {
  color: var(--muted-2);
}

.weak-banner {
  margin-bottom: 10px;
  animation: ts-rise 0.2s ease both;
}

.weak-banner .banner-title {
  font-size: 13px;
  font-weight: 700;
}

.evidence-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.results-foot-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin: 11px 4px 0;
  color: var(--muted-2);
  font-size: 11.5px;
  line-height: 1.55;
}

.results-foot-note > .app-icon {
  margin-top: 2px;
  flex: none;
}

.results-idle {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  padding: 15px;
  border-style: dashed;
  border-color: var(--border-strong);
  background: rgba(255, 255, 255, 0.62);
  box-shadow: none;
}

.idle-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 38px;
  height: 38px;
  border: 1px solid var(--primary-border);
  border-radius: 12px;
  background: var(--primary-soft);
  color: var(--primary-strong);
}

.idle-body {
  min-width: 0;
}

.idle-body h3 {
  font-size: 14px;
  font-weight: 700;
}

.idle-body p {
  margin-top: 3px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.68;
}

.example-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 9px;
}

.example-cap {
  color: var(--muted-2);
  font-size: 11.5px;
}

.example-chip {
  padding: 3px 9px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: #fff;
  color: var(--ink-2);
  font-size: 11.5px;
  line-height: 1.5;
  cursor: pointer;
  transition: border-color 0.16s ease, color 0.16s ease, background-color 0.16s ease;
}

.example-chip:hover {
  border-color: var(--primary-border);
  background: var(--primary-soft);
  color: var(--primary-strong);
}

.skeleton-result {
  margin-bottom: 10px;
  padding: 15px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: #fff;
  box-shadow: var(--shadow-sm);
}

.search-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 22px 18px 20px;
  border-color: var(--danger-border);
  text-align: center;
}

.search-error-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  border: 1px solid var(--danger-border);
  border-radius: 15px;
  background: var(--danger-soft);
  color: var(--danger-strong);
}

.search-error h3 {
  margin-top: 10px;
  font-size: 16px;
  font-weight: 800;
}

.search-error-msg {
  max-width: 380px;
  margin-top: 5px;
  color: var(--ink-2);
  font-size: 13px;
  line-height: 1.65;
  overflow-wrap: anywhere;
}

.search-error-tags {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
  margin-top: 9px;
}

.search-error-hint {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  max-width: 390px;
  margin-top: 9px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.6;
  text-align: left;
}

.search-error-hint > .app-icon {
  margin-top: 2px;
  flex: none;
}

.search-error-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 7px;
  margin-top: 13px;
}

.empty-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 24px 18px 20px;
  border-style: dashed;
  border-color: var(--border-strong);
  background: rgba(255, 255, 255, 0.72);
  box-shadow: none;
  text-align: center;
}

.empty-result-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 54px;
  height: 54px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--surface-2);
  color: var(--muted);
}

.empty-result h3 {
  margin-top: 10px;
  font-size: 16px;
  font-weight: 800;
}

.empty-result-msg {
  max-width: 370px;
  margin-top: 5px;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.65;
}

.empty-tips {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 11px;
  text-align: left;
}

.empty-tips li {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  color: var(--ink-2);
  font-size: 12px;
  line-height: 1.6;
}

.empty-tips li > .app-icon {
  margin-top: 3px;
  color: var(--primary);
  flex: none;
}

.empty-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
  margin-top: 13px;
}

/* ---------- 解析 / 失败 / 错误状态 ---------- */

.watch-state-wrap {
  max-width: 740px;
  margin: 16px auto 0;
}

.process-card {
  padding: 26px 26px 22px;
}

.process-top {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}

.process-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 56px;
  height: 56px;
  border: 1px solid var(--primary-border);
  border-radius: 17px;
  background: var(--primary-soft);
  color: var(--primary-strong);
}

.process-icon--fail {
  border-color: var(--danger-border);
  background: var(--danger-soft);
  color: var(--danger-strong);
}

.process-icon--warn {
  border-color: var(--warn-border);
  background: var(--warn-soft);
  color: var(--warn);
}

.process-top h2 {
  font-size: 22px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.process-desc {
  max-width: 560px;
  margin-top: 5px;
  color: var(--muted);
  font-size: 13.5px;
  line-height: 1.72;
}

.process-facts {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-top: 18px;
}

.process-fact {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 10px 11px;
  border: 1px solid var(--border);
  border-radius: 11px;
  background: var(--surface-2);
}

.pf-key {
  flex: none;
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.5;
}

.pf-val {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 5px;
  color: var(--ink-2);
  font-size: 12.5px;
  font-weight: 600;
  line-height: 1.5;
}

.process-track {
  position: relative;
  height: 6px;
  margin-top: 14px;
  overflow: hidden;
  border-radius: 999px;
  background: #e9ebf6;
}

.process-track > span {
  position: absolute;
  top: 0;
  bottom: 0;
  left: -38%;
  width: 38%;
  border-radius: 999px;
  background: linear-gradient(90deg, #818cf8, #4f46e5);
  animation: ts-indeterminate 1.7s ease-in-out infinite;
}

.process-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 9px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.6;
}

.process-note > .app-icon {
  margin-top: 2px;
  flex: none;
}

.watch-warn-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 9px;
  color: var(--warn);
  font-size: 12px;
  line-height: 1.55;
}

.watch-warn-list li {
  display: flex;
  align-items: flex-start;
  gap: 5px;
}

.watch-warn-list li > .app-icon {
  margin-top: 2px;
  flex: none;
}

.poll-inline {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 9px;
  color: var(--warn);
  font-size: 12px;
  line-height: 1.55;
}

.poll-inline > .app-icon {
  margin-top: 2px;
  flex: none;
}

.state-actions-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 17px;
}

.fail-detail {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 16px;
  padding: 12px 13px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--surface-2);
}

.fail-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  font-size: 13px;
  line-height: 1.62;
}

.fail-row > .pf-key {
  width: 46px;
  padding-top: 1px;
}

.fail-message {
  min-width: 0;
  color: var(--ink-2);
  font-weight: 500;
  overflow-wrap: anywhere;
}

.fail-row .watch-warn-list {
  margin-top: 0;
}

.fail-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.55;
}

.fail-note > .app-icon {
  margin-top: 2px;
  flex: none;
}

.fail-action-error {
  margin-top: 12px;
}

.fail-http {
  margin-left: 5px;
}

/* ---------- 载入骨架 ---------- */

.watch-loading {
  padding-top: 8px;
}

.watch-loading-grid {
  display: grid;
  grid-template-columns: minmax(0, 64fr) minmax(0, 36fr);
  gap: 20px;
  align-items: start;
}

/* ---------- 响应式 ---------- */

@media (max-width: 1100px) {
  .kbd-hint {
    display: none;
  }
  .search-submit {
    min-width: 96px;
    padding: 0 10px;
  }
  .watch-mode-tag {
    display: none;
  }
}

@media (max-width: 960px) {
  .watch-grid,
  .watch-loading-grid {
    grid-template-columns: 1fr;
    gap: 14px;
  }
  .right-col {
    gap: 12px;
  }
  .utterance-list {
    max-height: 300px;
  }
  .frame-list {
    max-height: 340px;
  }
  .watch-head {
    margin-bottom: 11px;
  }
}

@media (max-width: 640px) {
  .watch-page {
    padding-top: 10px;
  }
  .watch-title-row h1 {
    font-size: 20px;
  }
  .search-panel {
    padding: 13px 12px 11px;
  }
  .mode-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .mode-desc {
    display: none;
  }
  .kbd-hint {
    display: none;
  }
  .search-submit {
    min-width: 92px;
  }
  .process-card {
    padding: 20px 16px 18px;
  }
  .process-top h2 {
    font-size: 19px;
  }
  .process-icon {
    width: 46px;
    height: 46px;
    border-radius: 14px;
  }
  .process-facts {
    grid-template-columns: 1fr;
  }
  .timeline-current {
    display: none;
  }
  .anchor-strip {
    padding: 8px 11px;
  }
}

@media (max-width: 520px) {
  .frame-list {
    grid-template-columns: 1fr;
  }
  .search-form {
    gap: 6px;
  }
  .search-submit {
    min-width: 84px;
    font-size: 12.5px;
  }
  .search-foot-hint {
    display: none;
  }
  .example-row {
    gap: 4px;
  }
  .results-idle {
    padding: 13px;
  }
}
/* ===== 2026-12 视觉升级：证据工作台 ===== */

.watch-page {
  max-width: 1360px;
  padding-top: 26px;
  padding-bottom: 58px;
}

.watch-head {
  align-items: center;
  margin-bottom: 22px;
  padding: 0 2px;
}

.watch-head-left {
  align-items: center;
  gap: 14px;
}

.back-btn {
  width: 38px;
  height: 38px;
  margin-top: 0;
  border-color: var(--border-strong);
  border-radius: 50%;
  background: transparent;
  box-shadow: none;
}

.back-btn:hover {
  border-color: var(--ink);
  background: var(--surface);
  color: var(--ink);
}

.watch-title-row {
  gap: 6px 12px;
  align-items: center;
}

.watch-title-row h1 {
  font-family: var(--font-display);
  font-size: clamp(26px, 2.8vw, 38px);
  font-weight: 900;
  line-height: 1.24;
  letter-spacing: -0.012em;
}

.watch-title-row .badge {
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--ok);
  font-size: 11.5px;
  font-weight: 500;
  gap: 5px;
}

.status-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--ok);
}

.watch-meta {
  gap: 2px 0;
  margin-top: 6px;
  color: var(--muted);
  font-size: 12px;
}

.watch-meta > span + span::before {
  content: "·";
  margin: 0 8px;
  color: var(--muted-2);
}

.channel-meta {
  color: var(--ink-2);
  font-weight: 500;
}

.watch-mode-tag {
  display: none;
}

.watch-grid {
  grid-template-columns: minmax(0, 1.58fr) minmax(350px, 1fr);
  gap: 28px;
}

.right-col {
  gap: 20px;
}

/* 播放器与时间轴 */
.player-panel {
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: var(--surface);
  box-shadow: var(--shadow);
}

.player-shell {
  background: #100e0c;
}

.player-video {
  background: #100e0c;
}

.seek-feedback {
  margin: 10px 14px 0;
  border-radius: 7px;
}

.anchor-strip {
  padding: 11px 16px 2px;
}

.anchor-strip-label {
  color: var(--muted);
  font-size: 11px;
  font-weight: 500;
}

.anchor-chip {
  border-radius: 6px;
  background: var(--surface-2);
  box-shadow: none;
}

.anchor-chip.is-selected {
  background: var(--primary-soft);
}

.timeline-tabs {
  align-items: center;
  gap: 22px;
  padding: 0 16px;
  margin-top: 6px;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

.tab-btn {
  height: 44px;
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  color: var(--muted);
  font-size: 12.5px;
  font-weight: 500;
  gap: 5px;
}

.tab-btn.is-active {
  color: var(--ink);
  font-weight: 700;
  background: transparent;
}

.tab-btn.is-active::after {
  left: 0;
  right: 0;
  height: 2px;
  border-radius: 0;
  background: var(--ink);
}

.tab-count {
  min-width: 0;
  height: auto;
  padding: 0;
  border-radius: 0;
  background: transparent;
  color: var(--muted-2);
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 400;
}

.tab-btn.is-active .tab-count {
  background: transparent;
  color: var(--ink-2);
}

.timeline-current {
  color: var(--muted-2);
  font-family: var(--font-mono);
  font-size: 10.5px;
}

.timeline-panel {
  padding: 8px 10px 12px;
  background: var(--surface);
}

.utterance-item {
  border-radius: 6px;
  padding: 9px 10px;
}

.utterance-item.is-current {
  background: var(--surface-2);
  border-color: var(--border);
}

.u-time {
  font-family: var(--font-mono);
}

.u-text {
  font-size: 13px;
  line-height: 1.72;
}

.ev-tag {
  border-radius: 4px;
}

.frame-list {
  gap: 10px;
}

.frame-item {
  border-radius: 8px;
}

.frame-thumb,
.frame-thumb img {
  border-radius: 6px;
}

/* 检索面板 */
.search-panel {
  padding: 22px 22px 18px;
  border-radius: 14px;
  background: var(--surface);
}

.search-panel-head {
  margin-bottom: 16px;
}

.search-panel-head h2 {
  font-family: var(--font-display);
  font-size: 27px;
  font-weight: 900;
  letter-spacing: -0.012em;
  line-height: 1.25;
}

.search-form {
  gap: 8px;
}

.query-field {
  height: 48px;
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  background: var(--surface);
}

.query-field:focus-within {
  border-color: var(--ink-2);
  box-shadow: 0 0 0 3px rgba(31, 28, 23, 0.07);
}

.query-icon {
  left: 13px;
  color: var(--muted-2);
}

.query-input {
  padding: 0 36px 0 39px;
  font-size: 13.5px;
  font-weight: 400;
}

.search-submit {
  height: 48px;
  min-width: 88px;
  border-radius: 8px;
  font-size: 13.5px;
}

.mode-block {
  margin-top: 16px;
}

.mode-grid {
  display: flex;
  gap: 0;
  border-bottom: 1px solid var(--border);
}

.mode-btn {
  flex: 1;
  align-items: center;
  padding: 7px 4px 9px;
  border: 0;
  border-radius: 0;
  background: transparent;
  text-align: center;
  box-shadow: inset 0 -2px 0 transparent;
  transition: color 0.16s ease, box-shadow 0.16s ease;
}

.mode-btn:hover:not(:disabled) {
  border-color: transparent;
  background: transparent;
}

.mode-btn.is-active {
  border-color: transparent;
  background: transparent;
  box-shadow: inset 0 -2px 0 var(--ink);
}

.mode-btn-top {
  justify-content: center;
  gap: 4px;
}

.mode-btn-label {
  color: var(--muted);
  font-size: 12.5px;
  font-weight: 500;
}

.mode-btn:hover:not(:disabled) .mode-btn-label {
  color: var(--ink);
}

.mode-btn.is-active .mode-btn-label {
  color: var(--ink);
  font-weight: 700;
}

.mode-btn-code {
  display: none;
}

.mode-check {
  color: var(--ink);
}

.mode-btn:disabled,
.mode-btn.is-disabled {
  background: transparent;
  opacity: 0.4;
}

.mode-note {
  margin-top: 9px;
  font-size: 11.5px;
}

.search-foot {
  margin-top: 13px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
  gap: 8px;
}

.topk-field {
  color: var(--muted-2);
  font-size: 11px;
  letter-spacing: 0.04em;
}

.topk-hint,
.search-foot-hint {
  display: none;
}

.topk-select {
  height: 27px;
  border-color: transparent;
  border-bottom: 1px solid var(--border-strong);
  border-radius: 0;
  background: transparent;
  color: var(--ink-2);
  font-size: 11.5px;
  font-weight: 500;
}

/* 结果区 */
.results-section {
  min-height: 100px;
}

.results-head {
  margin: 0 2px 10px;
}

.results-head-row {
  align-items: center;
}

.results-head h2 {
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 900;
  letter-spacing: -0.01em;
}

.result-status {
  font-size: 11.5px;
  font-weight: 600;
}

.results-query {
  margin-top: 2px;
  color: var(--muted-2);
  font-size: 12.5px;
}

.result-facts {
  display: none;
}

.weak-banner {
  margin-bottom: 12px;
  padding: 9px 11px;
}

.evidence-list {
  gap: 12px;
}

.results-foot-note {
  margin: 14px 2px 0;
  color: var(--muted-2);
  font-size: 10.5px;
  line-height: 1.6;
}

.results-idle {
  display: block;
  padding: 22px 2px 8px;
  border: 0;
  border-top: 1px solid var(--border);
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.idle-body h3 {
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 900;
  letter-spacing: -0.01em;
}

.idle-body p {
  margin-top: 5px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.75;
}

.example-row {
  gap: 8px 10px;
  margin-top: 14px;
}

.example-cap {
  color: var(--muted-2);
  font-size: 11px;
  letter-spacing: 0.04em;
}

.example-chip {
  padding: 3px 0;
  border: 0;
  border-bottom: 1px solid var(--border-strong);
  border-radius: 0;
  background: transparent;
  color: var(--ink-2);
  font-size: 12px;
}

.example-chip:hover {
  border-color: var(--ink);
  background: transparent;
  color: var(--primary-strong);
}

.skeleton-result {
  border-radius: 12px;
  background: var(--surface);
  box-shadow: none;
}

.search-error,
.empty-result {
  border-radius: 12px;
}

.empty-result {
  padding: 26px 20px;
  text-align: center;
}

.empty-result h3 {
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 900;
}

.empty-result-icon {
  border-radius: 50%;
}

.empty-tips {
  text-align: left;
}

/* 解析中 / 失败状态 */
.process-card {
  padding: 30px 32px;
  border-radius: 14px;
}

.process-top {
  gap: 18px;
}

.process-icon {
  border-radius: 50%;
  background: var(--surface-2);
  border-color: var(--border);
  color: var(--ink-2);
}

.process-top h2 {
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 900;
  line-height: 1.3;
}

.process-desc {
  max-width: 620px;
  margin-top: 6px;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.75;
}

.process-facts {
  gap: 0;
  margin-top: 22px;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  padding: 14px 0;
}

.process-fact {
  padding: 0 22px;
}

.process-fact:first-child {
  padding-left: 0;
}

.pf-key {
  color: var(--muted-2);
  font-size: 10.5px;
  letter-spacing: 0.08em;
  font-weight: 500;
}

.pf-val {
  margin-top: 3px;
  font-size: 14px;
}

.process-card .eyebrow {
  display: none;
}

.process-card .state-actions-row {
  margin-top: 20px;
}

.fail-detail {
  margin-top: 18px;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  padding: 12px 0;
}

@media (max-width: 1040px) {
  .watch-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .right-col {
    gap: 24px;
  }
}

@media (max-width: 600px) {
  .watch-page {
    padding-top: 16px;
  }
  .watch-head {
    align-items: flex-start;
  }
  .search-panel {
    padding: 18px 16px 14px;
  }
}
</style>
