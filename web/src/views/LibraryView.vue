<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import {
  errorInfo,
  getJob,
  isAbortError,
  listVideos,
  retryVideo,
  uploadVideo,
} from '../api'
import type { ErrorInfo } from '../api'
import type { Job, Video } from '../types'
import { isTerminalState, jobErrorMessage } from '../utils/labels'
import { fmtBytes, stripExtension } from '../utils/format'
import Icon from '../components/Icon.vue'
import VideoCard from '../components/VideoCard.vue'

/**
 * 视频库：导入 / 上传进度 / 每秒轮询任务 / 状态卡片 / 重试。
 * 轮询只针对非终态任务；ready / failed / interrupted 立即停止，组件卸载时清理定时器与上传。
 */

type NoticeKind = 'info' | 'success' | 'warn' | 'danger'

interface Notice {
  kind: NoticeKind
  text: string
}

const videos = ref<Video[]>([])
const loading = ref(true)
const loadError = ref<ErrorInfo | null>(null)
const refreshing = ref(false)
const notice = ref<Notice | null>(null)

/** 已知任务快照：jobId → Job（轮询结果 / 列表中的 latest_job）。 */
const liveJobs = reactive<Record<string, Job>>({})
/** 正在轮询的任务：videoId → jobId。终态会从这里移除。 */
const polledJobs = reactive<Record<string, string>>({})
/** 卡片当前应展示的任务：videoId → jobId（重试后新任务、或列表尚未追上时保留）。 */
const displayJobIds = reactive<Record<string, string>>({})
const cacheHits = reactive<Record<string, boolean>>({})
const retrying = reactive<Record<string, boolean>>({})
const pollErrors = reactive<Record<string, string>>({})

const fileInput = ref<HTMLInputElement | null>(null)
const uploading = ref(false)
const uploadFile = ref<File | null>(null)
const uploadPercent = ref(0)
const uploadingAbort = ref<AbortController | null>(null)
const dragging = ref(false)

let pollTimer: number | null = null
let pollBusy = false
let noticeTimer: number | null = null
let dragDepth = 0
let disposed = false

const cards = computed(() =>
  videos.value.map((video) => ({
    video,
    job: jobForVideo(video),
  })),
)

const readyCount = computed(() => cards.value.filter((item) => item.job.state === 'ready').length)
const processingCount = computed(
  () => cards.value.filter((item) => item.job.state === 'queued' || item.job.state === 'processing').length,
)
const issueCount = computed(
  () => cards.value.filter((item) => item.job.state === 'failed' || item.job.state === 'interrupted').length,
)

function jobForVideo(video: Video): Job {
  const overrideId = displayJobIds[video.id]
  if (overrideId) {
    const override = liveJobs[overrideId]
    if (override) return override
  }
  return liveJobs[video.latest_job.id] ?? video.latest_job
}

function makePlaceholderJob(videoId: string, jobId: string): Job {
  return {
    id: jobId,
    video_id: videoId,
    rev: '',
    state: 'queued',
    stage: null,
    elapsed_ms: 0,
    error_code: null,
    warnings: [],
    retryable: false,
    updated_at: new Date().toISOString(),
  }
}

function makePlaceholderVideo(videoId: string, fileName: string, job: Job): Video {
  return {
    id: videoId,
    name: stripExtension(fileName),
    duration_ms: 0,
    active_rev: null,
    channels: [],
    media_url: '',
    latest_job: job,
    created_at: new Date().toISOString(),
  }
}

/* ------------------------------ 提示条 ------------------------------ */

function clearNoticeTimer(): void {
  if (noticeTimer !== null) {
    window.clearTimeout(noticeTimer)
    noticeTimer = null
  }
}

function setNotice(kind: NoticeKind, text: string, persist = false): void {
  clearNoticeTimer()
  notice.value = { kind, text }
  if (!persist) {
    noticeTimer = window.setTimeout(() => {
      noticeTimer = null
      notice.value = null
    }, 9000)
  }
}

function dismissNotice(): void {
  clearNoticeTimer()
  notice.value = null
}

function noticeIcon(kind: NoticeKind): string {
  switch (kind) {
    case 'success':
      return 'check-circle'
    case 'warn':
      return 'alert-circle'
    case 'danger':
      return 'alert-triangle'
    default:
      return 'info'
  }
}

/* ------------------------------ 列表与轮询 ------------------------------ */

function reconcileAfterList(): void {
  const seen = new Set<string>()
  for (const video of videos.value) {
    seen.add(video.id)
    const latest = video.latest_job
    if (!latest) continue
    const overrideId = displayJobIds[video.id]

    // 本地有更新的任务覆盖（刚重试，或任务已终态但列表还没追上）：保留本地状态。
    if (overrideId && overrideId !== latest.id) {
      const override = liveJobs[overrideId]
      if (override && !isTerminalState(override.state)) {
        polledJobs[video.id] = overrideId
      } else {
        delete polledJobs[video.id]
      }
      continue
    }

    if (!liveJobs[latest.id]) liveJobs[latest.id] = latest
    if (isTerminalState(latest.state)) {
      delete polledJobs[video.id]
      delete displayJobIds[video.id]
    } else {
      displayJobIds[video.id] = latest.id
      polledJobs[video.id] = latest.id
    }
  }

  for (const id of Object.keys(polledJobs)) {
    if (!seen.has(id)) {
      delete polledJobs[id]
      delete pollErrors[id]
    }
  }
  for (const id of Object.keys(displayJobIds)) {
    if (!seen.has(id)) delete displayJobIds[id]
  }
  for (const id of Object.keys(pollErrors)) {
    if (!polledJobs[id]) delete pollErrors[id]
  }
  ensurePolling()
}

async function refreshVideos(silent = false): Promise<boolean> {
  if (silent) refreshing.value = true
  try {
    const data = await listVideos()
    if (disposed) return false
    const fetched = Array.isArray(data?.items) ? data.items : []
    const fetchedIds = new Set(fetched.map((item) => item.id))
    // 列表短暂未包含刚上传的视频时，保留本地占位直到服务端追上。
    const localOnly = videos.value.filter(
      (video) =>
        !fetchedIds.has(video.id) && Boolean(polledJobs[video.id] || displayJobIds[video.id]),
    )
    videos.value = [...localOnly, ...fetched]
    loadError.value = null
    reconcileAfterList()
    return true
  } catch (err) {
    if (disposed) return false
    const info = errorInfo(err)
    if (!silent && videos.value.length === 0) {
      loadError.value = info
    } else {
      setNotice('danger', `刷新视频列表失败：${info.message}`, true)
    }
    return false
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

function ensurePolling(): void {
  if (disposed) return
  const hasActive = Object.keys(polledJobs).length > 0
  if (hasActive && pollTimer === null) {
    pollTimer = window.setInterval(() => {
      void pollTick()
    }, 1000)
  } else if (!hasActive && pollTimer !== null) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
}

function trackJob(videoId: string, jobId: string, placeholder?: Job): void {
  const job = placeholder ?? makePlaceholderJob(videoId, jobId)
  liveJobs[jobId] = job
  polledJobs[videoId] = jobId
  displayJobIds[videoId] = jobId
  delete pollErrors[videoId]
  ensurePolling()
}

async function pollTick(): Promise<void> {
  if (disposed || pollBusy) return
  const entries = Object.entries(polledJobs)
  if (!entries.length) {
    ensurePolling()
    return
  }
  pollBusy = true
  try {
    for (const [videoId, jobId] of entries) {
      if (disposed || polledJobs[videoId] !== jobId) continue
      try {
        const job = await getJob(jobId)
        if (disposed || polledJobs[videoId] !== jobId) continue
        liveJobs[jobId] = job
        delete pollErrors[videoId]
        if (isTerminalState(job.state)) {
          delete polledJobs[videoId]
          await handleTerminalJob(videoId, job)
        }
      } catch (err) {
        if (disposed || polledJobs[videoId] !== jobId) continue
        const info = errorInfo(err)
        pollErrors[videoId] = info.message
        if (info.status === 404) {
          // 任务或视频已不存在：停止轮询刷新列表，交给列表 / 错误态处理。
          delete polledJobs[videoId]
          await refreshVideos(true)
        }
      }
    }
  } finally {
    pollBusy = false
    if (!disposed) ensurePolling()
  }
}

async function handleTerminalJob(videoId: string, job: Job): Promise<void> {
  if (disposed) return
  delete polledJobs[videoId]
  const wasCacheHit = Boolean(cacheHits[videoId])
  const ok = await refreshVideos(true)
  if (disposed) return
  const refreshed = ok ? videos.value.find((item) => item.id === videoId) : undefined
  if (refreshed && refreshed.latest_job.id === job.id) {
    delete displayJobIds[videoId]
  }
  const title = refreshed ? `《${refreshed.name}》` : '视频'
  if (job.state === 'ready') {
    setNotice(
      'success',
      wasCacheHit
        ? `${title}命中已有可复用索引，现已就绪，可打开工作台检索证据。`
        : `${title}解析完成，现在可以打开工作台检索证据。`,
    )
  } else if (job.state === 'failed') {
    setNotice('danger', `${title}解析失败：${jobErrorMessage(job)}`, true)
  } else if (job.state === 'interrupted') {
    setNotice('warn', `${title}解析被中断，可在卡片上点击「重试解析」继续。`, true)
  }
  ensurePolling()
}

async function reload(): Promise<void> {
  if (loading.value) return
  loadError.value = null
  loading.value = true
  await refreshVideos(false)
}

/* ------------------------------ 重试 ------------------------------ */

async function handleRetry(videoId: string): Promise<void> {
  if (retrying[videoId]) return
  retrying[videoId] = true
  try {
    const res = await retryVideo(videoId)
    if (disposed) return
    cacheHits[videoId] = Boolean(res.cache_hit)
    trackJob(videoId, res.job_id)
    setNotice(
      'info',
      res.cache_hit ? '命中有可复用索引，正在重新载入解析结果…' : '已重新提交解析任务，正在排队…',
    )
    void refreshVideos(true)
  } catch (err) {
    if (disposed) return
    const info = errorInfo(err)
    setNotice('danger', `重试失败：${info.message}`, true)
    if (info.status === 409) void refreshVideos(true)
  } finally {
    retrying[videoId] = false
  }
}

/* ------------------------------ 上传 ------------------------------ */

function onPickClick(): void {
  if (uploading.value) return
  fileInput.value?.click()
}

function isMp4File(file: File): boolean {
  return /\.mp4$/i.test(file.name.trim())
}

function onFileChange(event: Event): void {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  // 允许再次选择同一个文件时仍触发 change。
  input.value = ''
  if (file) void handleFile(file)
}

async function handleFile(file: File): Promise<void> {
  if (disposed) return
  if (uploading.value) {
    setNotice('warn', '已有视频正在上传，请等待本次上传完成或先取消。', true)
    return
  }
  if (!isMp4File(file)) {
    setNotice('danger', `仅支持 .mp4 视频文件，当前选择的是「${file.name}」。`, true)
    return
  }
  dismissNotice()
  uploading.value = true
  uploadFile.value = file
  uploadPercent.value = 0
  const controller = new AbortController()
  uploadingAbort.value = controller
  try {
    const res = await uploadVideo(file, {
      signal: controller.signal,
      onProgress: (percent) => {
        if (!disposed && uploadingAbort.value === controller) uploadPercent.value = percent
      },
    })
    if (disposed) return
    const placeholderJob = makePlaceholderJob(res.video_id, res.job_id)
    if (!videos.value.some((video) => video.id === res.video_id)) {
      videos.value = [makePlaceholderVideo(res.video_id, file.name, placeholderJob), ...videos.value]
    }
    cacheHits[res.video_id] = Boolean(res.cache_hit)
    trackJob(res.video_id, res.job_id, placeholderJob)
    setNotice(
      'info',
      res.cache_hit
        ? `《${stripExtension(file.name)}》命中已有可复用索引，正在载入…`
        : `《${stripExtension(file.name)}》上传完成，已开始解析。`,
    )
    void refreshVideos(true)
  } catch (err) {
    if (disposed) return
    if (isAbortError(err) || controller.signal.aborted) {
      setNotice('info', '已取消上传。')
      return
    }
    const info = errorInfo(err)
    setNotice('danger', `上传失败：${info.message}`, true)
  } finally {
    if (uploadingAbort.value === controller) uploadingAbort.value = null
    if (!disposed) {
      uploading.value = false
      uploadFile.value = null
    }
  }
}

function cancelUpload(): void {
  uploadingAbort.value?.abort()
}

function hasFileDrag(event: DragEvent): boolean {
  const types = event.dataTransfer?.types
  if (!types) return false
  return Array.from(types).includes('Files')
}

function onDragEnter(event: DragEvent): void {
  if (!hasFileDrag(event)) return
  dragDepth += 1
  dragging.value = true
}

function onDragOver(event: DragEvent): void {
  if (!hasFileDrag(event)) return
  event.preventDefault()
  if (event.dataTransfer) event.dataTransfer.dropEffect = 'copy'
}

function onDragLeave(): void {
  if (dragDepth <= 0) return
  dragDepth = Math.max(0, dragDepth - 1)
  if (dragDepth === 0) dragging.value = false
}

function resetDrag(): void {
  dragDepth = 0
  dragging.value = false
}

function onDrop(event: DragEvent): void {
  event.preventDefault()
  const files = Array.from(event.dataTransfer?.files ?? [])
  resetDrag()
  if (!files.length) return
  if (files.length > 1) {
    setNotice('info', `一次只能导入一个视频，已选择第一个文件「${files[0].name}」。`)
  }
  void handleFile(files[0])
}

/* ------------------------------ 生命周期 ------------------------------ */

onMounted(() => {
  window.addEventListener('dragenter', onDragEnter)
  window.addEventListener('dragover', onDragOver)
  window.addEventListener('dragleave', onDragLeave)
  window.addEventListener('drop', onDrop)
  window.addEventListener('blur', resetDrag)
  void refreshVideos(false)
})

onBeforeUnmount(() => {
  disposed = true
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
  clearNoticeTimer()
  uploadingAbort.value?.abort()
  uploadingAbort.value = null
  window.removeEventListener('dragenter', onDragEnter)
  window.removeEventListener('dragover', onDragOver)
  window.removeEventListener('dragleave', onDragLeave)
  window.removeEventListener('drop', onDrop)
  window.removeEventListener('blur', resetDrag)
})
</script>

<template>
  <div class="page-shell library-page">
    <input
      ref="fileInput"
      class="sr-only"
      type="file"
      accept=".mp4,video/mp4"
      aria-hidden="true"
      tabindex="-1"
      @change="onFileChange"
    />

    <section class="hero">
      <div class="hero-copy">
        <h1>TimeSeek</h1>
        <p class="hero-lead">
          上传一段教学视频，复习时不用记时间、也不用拖进度条：<br />问一句你记得的话，就能找到老师讲过的原话、课件上的字，回到那一段原片。
        </p>
      </div>
      <div class="hero-side">
        <button
          type="button"
          class="btn btn-primary btn-lg hero-upload"
          :disabled="uploading"
          @click="onPickClick"
        >
          <span v-if="uploading" class="spinner" aria-hidden="true"></span>
          <Icon v-else name="upload" :size="17" />
          {{ uploading ? '正在上传…' : '导入视频' }}
        </button>
        <dl class="hero-stats">
          <div>
            <dt>视频</dt>
            <dd class="num">{{ videos.length || '—' }}</dd>
          </div>
          <div>
            <dt>评测题</dt>
            <dd class="num">54</dd>
          </div>
          <div>
            <dt>检索模式</dt>
            <dd class="num">4</dd>
          </div>
        </dl>
      </div>
    </section>

    <Transition name="fade">
      <div
        v-if="notice"
        class="banner notice-banner"
        :class="`banner-${notice.kind}`"
        role="status"
        aria-live="polite"
      >
        <Icon :name="noticeIcon(notice.kind)" :size="17" />
        <div class="banner-body">{{ notice.text }}</div>
        <button type="button" class="banner-close" aria-label="关闭提示" @click="dismissNotice">
          <Icon name="x" :size="15" />
        </button>
      </div>
    </Transition>

    <Transition name="fade">
      <div v-if="uploading && uploadFile" class="upload-panel card-flat" aria-live="polite">
        <span class="upload-icon"><Icon name="film" :size="20" /></span>
        <div class="upload-main">
          <div class="upload-head">
            <span class="upload-name" :title="uploadFile.name">{{ uploadFile.name }}</span>
            <span class="upload-size num">{{ fmtBytes(uploadFile.size) }}</span>
            <span class="upload-percent num">{{ uploadPercent }}%</span>
          </div>
          <div
            class="upload-track"
            role="progressbar"
            aria-label="上传进度"
            aria-valuemin="0"
            aria-valuemax="100"
            :aria-valuenow="uploadPercent"
          >
            <span :style="{ width: `${uploadPercent}%` }"></span>
          </div>
          <p class="upload-note">正在上传到本机…完成后自动解析。</p>
        </div>
        <button type="button" class="btn btn-ghost btn-sm upload-cancel" @click="cancelUpload">
          取消上传
        </button>
      </div>
    </Transition>

    <!-- 首次加载骨架 -->
    <div v-if="loading && videos.length === 0" class="loading-area" aria-busy="true">
      <span class="sr-only">正在加载视频库…</span>
      <div class="loading-grid" aria-hidden="true">
        <div v-for="n in 3" :key="n" class="skeleton-card">
          <div class="skeleton skeleton-cover"></div>
          <div class="skeleton-card-body">
            <div class="skeleton" style="height: 18px; width: 72%"></div>
            <div class="skeleton" style="height: 12px; width: 48%"></div>
            <div class="skeleton" style="height: 52px; width: 100%; margin-top: 4px"></div>
          </div>
        </div>
      </div>
    </div>

    <!-- 加载失败 -->
    <section v-else-if="loadError && videos.length === 0" class="state-panel card">
      <div class="state-icon state-icon--danger">
        <Icon name="alert-triangle" :size="28" />
      </div>
      <h2>视频库加载失败</h2>
      <p class="state-msg">{{ loadError.message }}</p>
      <span class="code-chip">{{ loadError.code }}</span>
      <div class="state-actions">
        <button type="button" class="btn btn-primary" :disabled="loading" @click="reload">
          <span v-if="loading" class="spinner" aria-hidden="true"></span>
          <Icon v-else name="refresh" :size="16" />
          重新加载
        </button>
      </div>
      <p class="state-hint">
        若提示无法连接，请确认 TimeSeek 后端服务已在 <span class="mono">127.0.0.1:8000</span> 启动。
      </p>
    </section>

    <!-- 空状态 -->
    <section v-else-if="videos.length === 0" class="empty-panel card">
      <div class="empty-art" aria-hidden="true">
        <span class="empty-art-back"></span>
        <span class="empty-art-main"><Icon name="film" :size="36" /></span>
        <span class="empty-art-float"><Icon name="search" :size="17" /></span>
        <span class="empty-art-spark"><Icon name="sparkles" :size="16" /></span>
      </div>
      <h2>视频库还是空的</h2>
      <p class="empty-lead">
        导入一段本地 MP4 教学视频。语音转写、关键帧 OCR 与向量索引都在本机完成，之后就能用一句话定位到原话与课件。
      </p>
      <button
        type="button"
        class="dropzone dropzone--big"
        :disabled="uploading"
        @click="onPickClick"
      >
        <span class="dz-icon dz-icon--big"><Icon name="upload" :size="22" /></span>
        <span class="dz-main">{{ uploading ? '正在上传视频…' : '拖拽 MP4 到这里，或点击选择文件' }}</span>
        <span class="dz-hint">仅支持 .mp4 · 一次导入一个文件</span>
      </button>
      <ol class="steps">
        <li>
          <span class="step-num mono">01</span>
          <div>
            <p class="step-title">导入 MP4</p>
            <p class="step-desc">本地教学录屏或课程回放</p>
          </div>
        </li>
        <li>
          <span class="step-num mono">02</span>
          <div>
            <p class="step-title">本机解析</p>
            <p class="step-desc">语音转写 · 关键帧 OCR · 建索引</p>
          </div>
        </li>
        <li>
          <span class="step-num mono">03</span>
          <div>
            <p class="step-title">提问定位</p>
            <p class="step-desc">证据卡 + 原话 + 画面 + 一键回看</p>
          </div>
        </li>
      </ol>
      <p class="sample-hint">
        <Icon name="info" :size="14" />
        <span>没有现成素材？可使用仓库 <code>samples/</code> 目录里的自制课件样片体验完整流程。</span>
      </p>
    </section>

    <!-- 视频列表 -->
    <template v-else>
      <div class="library-toolbar">
        <div class="toolbar-title">
          <h2>视频库</h2>
          <span class="count-pill num">{{ videos.length }}</span>
          <span class="toolbar-sub">
            {{ readyCount }} 个可检索<span v-if="processingCount > 0"> · {{ processingCount }} 个解析中</span>
            <span v-if="issueCount > 0"> · {{ issueCount }} 个需处理</span>
          </span>
        </div>
        <button
          type="button"
          class="btn btn-ghost btn-sm toolbar-refresh"
          :disabled="refreshing"
          title="刷新视频列表"
          @click="refreshVideos(false)"
        >
          <Icon name="refresh" :size="15" :class="{ 'is-spinning': refreshing }" />
          {{ refreshing ? '刷新中…' : '刷新' }}
        </button>
      </div>

      <button
        type="button"
        class="dropzone dropzone--compact"
        :disabled="uploading"
        @click="onPickClick"
      >
        <span class="dz-icon"><Icon name="upload" :size="15" /></span>
        <span class="dz-main">把 MP4 拖到这里，或点击选择文件</span>
        <span class="dz-hint">仅支持 .mp4</span>
      </button>

      <div class="video-grid">
        <VideoCard
          v-for="item in cards"
          :key="item.video.id"
          :video="item.video"
          :job="item.job"
          :cache-hit="Boolean(cacheHits[item.video.id])"
          :retrying="Boolean(retrying[item.video.id])"
          :poll-error="pollErrors[item.video.id] ?? ''"
          @retry="handleRetry"
        />
      </div>
    </template>

    <Teleport to="body">
      <Transition name="fade">
        <div v-if="dragging" class="drag-overlay" aria-hidden="true">
          <div class="drag-card">
            <span class="drag-icon"><Icon name="upload" :size="30" /></span>
            <p class="drag-title">松开鼠标，导入视频</p>
            <p class="drag-sub">仅支持 .mp4</p>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
.library-page {
  max-width: 1400px;
}

/* ---------- Hero ---------- */

.hero {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 32px;
  padding: 14px 4px 24px;
}

.hero-copy {
  min-width: 0;
}

.hero h1 {
  max-width: 780px;
  font-size: clamp(30px, 3.3vw, 44px);
  font-weight: 800;
  line-height: 1.16;
  letter-spacing: -0.03em;
  color: var(--ink);
}

.hero-lead {
  max-width: 680px;
  margin-top: 13px;
  color: var(--muted);
  font-size: 15px;
  line-height: 1.75;
}

.hero-side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 9px;
  flex: none;
  padding-bottom: 3px;
}

.hero-upload {
  min-width: 154px;
  box-shadow: 0 10px 26px rgba(79, 70, 229, 0.26);
}

.hero-trust {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--muted);
  font-size: 12px;
  white-space: nowrap;
}

/* ---------- 提示条与上传进度 ---------- */

.notice-banner {
  margin-bottom: 16px;
  animation: ts-rise 0.2s ease both;
}

.upload-panel {
  display: flex;
  align-items: center;
  gap: 13px;
  margin-bottom: 16px;
  padding: 13px 14px;
  border-color: var(--primary-border);
  background: linear-gradient(180deg, #fbfbff, #f6f7ff);
}

.upload-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  flex: none;
  border-radius: 12px;
  background: var(--primary-soft);
  color: var(--primary-strong);
  border: 1px solid var(--primary-border);
}

.upload-main {
  flex: 1;
  min-width: 0;
}

.upload-head {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px 10px;
  margin-bottom: 7px;
}

.upload-name {
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--ink);
  font-size: 13px;
  font-weight: 700;
}

.upload-size {
  color: var(--muted);
  font-size: 12px;
}

.upload-percent {
  margin-left: auto;
  color: var(--primary-strong);
  font-size: 12.5px;
  font-weight: 700;
}

.upload-track {
  height: 7px;
  overflow: hidden;
  border-radius: 999px;
  background: #e4e7f7;
}

.upload-track > span {
  display: block;
  height: 100%;
  min-width: 2px;
  border-radius: inherit;
  background: linear-gradient(90deg, #6366f1, #4f46e5);
  transition: width 0.2s ease;
}

.upload-note {
  margin-top: 6px;
  color: var(--muted);
  font-size: 12px;
}

.upload-cancel {
  flex: none;
  color: var(--ink-2);
}

/* ---------- 加载 / 错误 / 空状态 ---------- */

.loading-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}

.skeleton-card {
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  background: #fff;
  box-shadow: var(--shadow-sm);
}

.skeleton-cover {
  aspect-ratio: 16 / 9;
  border-radius: 0;
}

.skeleton-card-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 17px;
}

.state-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  max-width: 600px;
  margin: 28px auto 0;
  padding: 46px 28px 38px;
  text-align: center;
}

.state-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 62px;
  height: 62px;
  margin-bottom: 16px;
  border-radius: 19px;
  background: var(--primary-soft);
  color: var(--primary-strong);
  border: 1px solid var(--primary-border);
}

.state-icon--danger {
  background: var(--danger-soft);
  color: var(--danger-strong);
  border-color: var(--danger-border);
}

.state-panel h2 {
  font-size: 22px;
  letter-spacing: -0.02em;
}

.state-msg {
  max-width: 460px;
  margin: 9px 0 10px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1.7;
  overflow-wrap: anywhere;
}

.state-actions {
  display: flex;
  justify-content: center;
  gap: 10px;
  margin-top: 18px;
}

.state-hint {
  margin-top: 15px;
  color: var(--muted-2);
  font-size: 12px;
  line-height: 1.6;
}

.empty-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 46px 28px 32px;
  text-align: center;
  background: linear-gradient(180deg, #ffffff 0%, #fcfcff 100%);
}

.empty-art {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 108px;
  height: 104px;
  margin-bottom: 20px;
}

.empty-art-back {
  position: absolute;
  inset: 12px 14px 8px 12px;
  border-radius: 28px;
  background: linear-gradient(140deg, #eef0ff, #dfe4ff);
  transform: rotate(-7deg);
}

.empty-art-main {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 78px;
  height: 78px;
  border-radius: 23px;
  border: 1px solid var(--primary-border);
  background: #fff;
  color: var(--primary);
  box-shadow: 0 12px 26px rgba(79, 70, 229, 0.16);
}

.empty-art-float {
  position: absolute;
  right: 2px;
  bottom: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 12px;
  border: 1px solid var(--evidence-border);
  background: var(--evidence-soft);
  color: var(--evidence-strong);
  box-shadow: var(--shadow-sm);
  transform: rotate(6deg);
}

.empty-art-spark {
  position: absolute;
  left: 2px;
  top: 0;
  color: var(--evidence);
}

.empty-panel .eyebrow {
  margin-bottom: 8px;
}

.empty-panel h2 {
  font-size: 25px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.empty-lead {
  max-width: 660px;
  margin: 10px 0 22px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1.8;
}

.steps {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  width: 100%;
  max-width: 760px;
  margin-top: 26px;
  text-align: left;
}

.steps li {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 12px 13px;
  border: 1px solid var(--border);
  border-radius: 13px;
  background: var(--surface-2);
}

.step-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  flex: none;
  border-radius: 8px;
  background: var(--primary-soft);
  color: var(--primary-strong);
  font-size: 11px;
  font-weight: 700;
}

.step-title {
  color: var(--ink);
  font-size: 13px;
  font-weight: 700;
  line-height: 1.5;
}

.step-desc {
  margin-top: 2px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.55;
}

.sample-hint {
  display: inline-flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 20px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.6;
  text-align: left;
}

.sample-hint > .app-icon {
  margin-top: 2px;
  flex: none;
}

.sample-hint code {
  padding: 1px 5px;
  border: 1px solid var(--border);
  border-radius: 5px;
  background: var(--surface-2);
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--ink-2);
}

/* ---------- 拖拽区 ---------- */

.dropzone {
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--muted);
  font-family: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.18s ease, background-color 0.18s ease, color 0.18s ease;
}

.dropzone:disabled {
  cursor: not-allowed;
  opacity: 0.65;
}

.dropzone--compact {
  width: 100%;
  gap: 9px;
  margin-bottom: 18px;
  padding: 10px 14px;
  border: 1px dashed var(--border-strong);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.6);
  font-size: 13px;
}

.dropzone--compact:hover:not(:disabled) {
  border-color: var(--primary-border);
  background: #fbfbff;
}

.dropzone--compact:hover:not(:disabled) .dz-main {
  color: var(--primary-strong);
}

.dropzone--compact .dz-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  flex: none;
  border-radius: 8px;
  background: var(--primary-soft);
  color: var(--primary-strong);
}

.dz-main {
  color: var(--ink-2);
  font-weight: 600;
  transition: color 0.18s ease;
}

.dz-hint {
  margin-left: auto;
  color: var(--muted-2);
  font-size: 12px;
  white-space: nowrap;
}

.dropzone--big {
  flex-direction: column;
  gap: 6px;
  width: 100%;
  max-width: 640px;
  padding: 22px 20px;
  border: 1.5px dashed var(--border-strong);
  border-radius: 17px;
  background: var(--surface-2);
  text-align: center;
}

.dropzone--big:hover:not(:disabled) {
  border-color: var(--primary);
  background: #f8f8ff;
}

.dropzone--big:hover:not(:disabled) .dz-main {
  color: var(--primary-strong);
}

.dz-icon--big {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  margin-bottom: 3px;
  border-radius: 13px;
  background: var(--primary-soft);
  color: var(--primary-strong);
  border: 1px solid var(--primary-border);
}

.dropzone--big .dz-main {
  font-size: 14.5px;
}

.dropzone--big .dz-hint {
  margin-left: 0;
  white-space: normal;
  font-size: 12px;
}

/* ---------- 列表 ---------- */

.library-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
  padding: 0 2px;
}

.toolbar-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 7px 9px;
  min-width: 0;
}

.toolbar-title h2 {
  font-size: 18px;
  font-weight: 800;
  letter-spacing: -0.015em;
}

.count-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 24px;
  height: 22px;
  padding: 0 7px;
  border-radius: 999px;
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-strong);
  font-size: 12px;
  font-weight: 700;
}

.toolbar-sub {
  color: var(--muted);
  font-size: 12.5px;
}

.toolbar-refresh {
  flex: none;
  color: var(--muted);
}

.is-spinning {
  animation: ts-spin 0.8s linear infinite;
}

.video-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
  align-items: stretch;
}

/* ---------- 全屏拖拽遮罩 ---------- */

.drag-overlay {
  position: fixed;
  inset: 0;
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(22, 26, 44, 0.52);
  backdrop-filter: blur(5px);
  pointer-events: none;
}

.drag-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  min-width: min(420px, 90vw);
  padding: 38px 44px;
  border: 2px dashed rgba(255, 255, 255, 0.7);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: var(--shadow-lg);
  text-align: center;
  animation: ts-rise 0.18s ease both;
}

.drag-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 64px;
  height: 64px;
  margin-bottom: 7px;
  border-radius: 20px;
  background: var(--primary-soft);
  color: var(--primary);
  border: 1px solid var(--primary-border);
}

.drag-title {
  color: var(--ink);
  font-size: 20px;
  font-weight: 800;
}

.drag-sub {
  color: var(--muted);
  font-size: 13px;
}

/* ---------- 响应式 ---------- */

@media (max-width: 1080px) {
  .video-grid,
  .loading-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 860px) {
  .hero {
    flex-direction: column;
    align-items: flex-start;
    gap: 18px;
    padding-bottom: 20px;
  }
  .hero-side {
    flex-direction: row;
    align-items: center;
    gap: 14px;
    flex-wrap: wrap;
    padding-bottom: 0;
  }
  .steps {
    grid-template-columns: 1fr;
    max-width: 460px;
  }
  .dz-hint {
    display: none;
  }
  .dropzone--big .dz-hint {
    display: block;
  }
}

@media (max-width: 700px) {
  .video-grid,
  .loading-grid {
    grid-template-columns: 1fr;
    gap: 16px;
  }
  .hero {
    padding-top: 6px;
  }
  .hero-lead {
    font-size: 14px;
  }
  .empty-panel {
    padding: 34px 16px 26px;
  }
  .upload-panel {
    flex-wrap: wrap;
  }
  .upload-cancel {
    margin-left: auto;
  }
  .library-toolbar {
    margin-bottom: 8px;
  }
}
/* ===== 2026-12 视觉升级：暖纸编辑风 ===== */

.library-page {
  max-width: 1360px;
}

.hero {
  align-items: flex-end;
  gap: 40px;
  padding: 54px 2px 30px;
  margin-bottom: 8px;
  border-bottom: 1px solid var(--border);
}

.hero-copy {
  max-width: 820px;
}

.hero h1 {
  max-width: none;
  font-family: var(--font-display);
  font-size: clamp(48px, 6.2vw, 88px);
  font-weight: 900;
  line-height: 1.05;
  letter-spacing: -0.035em;
  color: var(--ink);
}

.hero-lead {
  max-width: 660px;
  margin-top: 20px;
  color: var(--muted);
  font-size: 15.5px;
  line-height: 1.85;
  text-wrap: pretty;
}

.hero-side {
  align-items: flex-end;
  gap: 22px;
  padding-bottom: 4px;
}

.hero-upload {
  min-width: 148px;
  height: 46px;
  box-shadow: none;
}

.hero-trust {
  display: none;
}

.hero-stats {
  display: flex;
  align-items: flex-end;
  gap: 24px;
  margin: 0;
  padding: 0;
}

.hero-stats > div {
  display: flex;
  flex-direction: column-reverse;
  align-items: flex-start;
  gap: 4px;
}

.hero-stats > div + div {
  padding-left: 24px;
  border-left: 1px solid var(--border);
}

.hero-stats dt {
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.12em;
}

.hero-stats dd {
  margin: 0;
  font-family: var(--font-serif-num);
  font-size: 29px;
  font-weight: 700;
  line-height: 1;
  color: var(--ink);
}

.notice-banner {
  margin: 18px 0 0;
}

.upload-panel {
  margin-top: 18px;
  border-color: var(--border-strong);
  background: var(--surface);
  box-shadow: none;
}

.upload-icon {
  border-radius: 8px;
  background: var(--surface-2);
  color: var(--primary-strong);
  border: 1px solid var(--border);
}

.dropzone--compact {
  width: 100%;
  gap: 10px;
  margin: 18px 0 22px;
  padding: 0 2px 14px;
  border: 0;
  border-bottom: 1px solid var(--border);
  border-radius: 0;
  background: transparent;
  font-size: 12.5px;
}

.dropzone--compact:hover:not(:disabled) {
  border-color: var(--border-strong);
  background: transparent;
}

.dropzone--compact .dz-icon {
  width: 25px;
  height: 25px;
  border-radius: 50%;
  border: 1px solid var(--border);
  background: var(--surface-2);
  color: var(--ink-2);
}

.dropzone--compact .dz-main {
  color: var(--muted);
  font-size: 12.5px;
  font-weight: 500;
}

.dropzone--compact:hover:not(:disabled) .dz-main {
  color: var(--primary-strong);
}

.dropzone--compact .dz-hint {
  font-size: 11px;
  color: var(--muted-2);
}

.library-toolbar {
  margin-bottom: 18px;
  padding: 0 2px;
}

.toolbar-title {
  gap: 4px 10px;
}

.toolbar-title h2 {
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 900;
  letter-spacing: -0.01em;
}

.count-pill {
  display: inline;
  min-width: 0;
  height: auto;
  padding: 0;
  border: 0;
  border-radius: 0;
  background: none;
  color: var(--muted);
  font-family: var(--font-serif-num);
  font-size: 17px;
  font-weight: 400;
}

.toolbar-sub {
  color: var(--muted-2);
  font-size: 11.5px;
}

.toolbar-refresh {
  color: var(--muted);
  font-size: 12px;
}

.video-grid {
  gap: 34px 24px;
  align-items: start;
}

.loading-grid {
  gap: 34px 24px;
}

.drag-overlay {
  background: rgba(31, 28, 23, 0.6);
}

.drag-card {
  border-color: rgba(255, 250, 244, 0.6);
  border-radius: 16px;
  background: var(--surface);
}

.drag-icon {
  border-radius: 10px;
  background: var(--surface-2);
  border-color: var(--border);
  color: var(--primary-strong);
}

.drag-title {
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 900;
}

@media (max-width: 860px) {
  .hero {
    flex-direction: column;
    align-items: flex-start;
    gap: 26px;
    padding: 36px 0 24px;
  }
  .hero-side {
    align-items: flex-start;
  }
}

@media (max-width: 560px) {
  .hero h1 {
    font-size: 44px;
  }
  .hero-stats {
    gap: 18px;
  }
  .hero-stats > div + div {
    padding-left: 18px;
  }
}
</style>
