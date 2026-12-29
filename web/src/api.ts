import type {
  ApiErrorBody,
  Experiment,
  Handout,
  Health,
  Job,
  LibraryResponse,
  PlanRequest,
  PlanResponse,
  PracticeQuestion,
  PracticeResponse,
  QARequest,
  QAResponse,
  SearchRequest,
  SearchResult,
  Timeline,
  UploadResponse,
  Video,
} from './types'

/**
 * 默认与页面同源：/api（Vite dev/preview 通过 proxy 转发到 127.0.0.1:8000；
 * 生产环境由 FastAPI 同时托管 dist 与 /api）。
 * 可用构建期环境变量 VITE_API_BASE 覆盖（一般不需要）。
 */
const RAW_BASE = ((import.meta.env.VITE_API_BASE as string | undefined) ?? '/api').trim()
export const API_BASE = (RAW_BASE || '/api').replace(/\/+$/, '')

export function apiUrl(path: string): string {
  const suffix = path.startsWith('/') ? path : `/${path}`
  return `${API_BASE}${suffix}`
}

/** 统一的接口错误：始终带 code / message / retryable，便于页面展示。 */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly retryable: boolean

  constructor(
    message: string,
    init: { code?: string; retryable?: boolean; status?: number } = {},
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = init.status ?? 0
    this.code = init.code ?? 'UNKNOWN_ERROR'
    this.retryable = init.retryable ?? false
  }
}

export interface ErrorInfo {
  code: string
  message: string
  retryable: boolean
  status: number
}

export function isAbortError(err: unknown): boolean {
  if (err instanceof DOMException) return err.name === 'AbortError'
  return err instanceof Error && err.name === 'AbortError'
}

export function errorInfo(err: unknown): ErrorInfo {
  if (err instanceof ApiError) {
    return { code: err.code, message: err.message, retryable: err.retryable, status: err.status }
  }
  if (err instanceof Error) {
    return {
      code: 'UNEXPECTED_ERROR',
      message: err.message || '发生未知错误，请稍后重试。',
      retryable: false,
      status: 0,
    }
  }
  return { code: 'UNEXPECTED_ERROR', message: '发生未知错误，请稍后重试。', retryable: false, status: 0 }
}

function networkError(): ApiError {
  return new ApiError(
    '无法连接后端服务。请确认 TimeSeek 服务已在 127.0.0.1:8000 启动，然后重试。',
    { code: 'NETWORK_ERROR', retryable: true, status: 0 },
  )
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isErrorBody(value: unknown): value is ApiErrorBody {
  return (
    isRecord(value) &&
    typeof value.code === 'string' &&
    typeof value.message === 'string' &&
    typeof value.retryable === 'boolean'
  )
}

function statusFallback(status: number): { code: string; message: string; retryable: boolean } {
  switch (status) {
    case 404:
      return { code: 'NOT_FOUND', message: '请求的资源不存在。', retryable: false }
    case 409:
      return { code: 'CONFLICT', message: '当前状态无法完成该操作，请稍后重试。', retryable: true }
    case 413:
      return { code: 'PAYLOAD_TOO_LARGE', message: '文件过大，服务器拒绝接收。', retryable: false }
    case 415:
      return { code: 'UNSUPPORTED_FORMAT', message: '不支持的文件格式，请上传 MP4 视频。', retryable: false }
    case 422:
      return { code: 'UNPROCESSABLE', message: '请求参数不合法，请检查输入后重试。', retryable: false }
    case 503:
      return { code: 'SERVICE_UNAVAILABLE', message: '模型尚未就绪，请稍后重试。', retryable: true }
    default:
      return {
        code: `HTTP_${status}`,
        message: `请求失败（HTTP ${status}），请稍后重试。`,
        retryable: status >= 500,
      }
  }
}

function errorFromBody(status: number, body: unknown): ApiError {
  if (isErrorBody(body)) {
    return new ApiError(body.message || statusFallback(status).message, {
      code: body.code,
      retryable: body.retryable,
      status,
    })
  }
  const fallback = statusFallback(status)
  return new ApiError(fallback.message, {
    code: fallback.code,
    retryable: fallback.retryable,
    status,
  })
}

function parseJson(text: string): unknown {
  if (!text) return null
  try {
    return JSON.parse(text) as unknown
  } catch {
    return null
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (!headers.has('Accept')) headers.set('Accept', 'application/json')
  if (init.body !== undefined && init.body !== null && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(apiUrl(path), { ...init, headers })
  } catch (err) {
    if (isAbortError(err)) throw err
    throw networkError()
  }

  let text = ''
  try {
    text = await response.text()
  } catch {
    text = ''
  }

  if (!response.ok) {
    throw errorFromBody(response.status, parseJson(text))
  }
  if (!text) return undefined as T
  try {
    return JSON.parse(text) as T
  } catch {
    throw new ApiError('服务返回了无法解析的响应，请稍后重试。', {
      code: 'BAD_RESPONSE',
      retryable: true,
      status: response.status,
    })
  }
}

const enc = encodeURIComponent

export function getHealth(signal?: AbortSignal): Promise<Health> {
  return request<Health>('/health', { signal })
}

export function listVideos(signal?: AbortSignal): Promise<LibraryResponse> {
  return request<LibraryResponse>('/videos', { signal })
}

export function getVideo(id: string, signal?: AbortSignal): Promise<Video> {
  return request<Video>(`/videos/${enc(id)}`, { signal })
}

export function getJob(id: string, signal?: AbortSignal): Promise<Job> {
  return request<Job>(`/jobs/${enc(id)}`, { signal })
}

export function retryVideo(id: string): Promise<UploadResponse> {
  return request<UploadResponse>(`/videos/${enc(id)}/retry`, { method: 'POST' })
}

export function getTimeline(id: string, rev?: string, signal?: AbortSignal): Promise<Timeline> {
  const query = rev ? `?rev=${enc(rev)}` : ''
  return request<Timeline>(`/videos/${enc(id)}/timeline${query}`, { signal })
}

export function searchVideo(
  id: string,
  payload: SearchRequest,
  signal?: AbortSignal,
): Promise<SearchResult> {
  return request<SearchResult>(`/videos/${enc(id)}/search`, {
    method: 'POST',
    body: JSON.stringify(payload),
    signal,
  })
}

export function getLatestExperiment(signal?: AbortSignal): Promise<Experiment> {
  return request<Experiment>('/experiments/latest', { signal })
}

/** 配套讲义：严格抽取式“视频 → 一本书”。 */
export function getHandout(id: string, signal?: AbortSignal): Promise<Handout> {
  return request<Handout>(`/videos/${enc(id)}/handout`, { signal })
}

/** 讲义下载地址：html（自包含、可打印 PDF）/ md / docx。 */
export function handoutDownloadUrl(id: string, format: 'html' | 'md' | 'docx' = 'html'): string {
  return apiUrl(`/videos/${enc(id)}/handout/download?format=${enc(format)}`)
}

/** 多智能体评议：答疑 + 可选的同学回答评议。 */
export function runAssistantQA(payload: QARequest, signal?: AbortSignal): Promise<QAResponse> {
  return request<QAResponse>('/assistant/qa', {
    method: 'POST',
    body: JSON.stringify(payload),
    signal,
  })
}

/** 多智能体评议：生成学习计划。 */
export function runAssistantPlan(payload: PlanRequest, signal?: AbortSignal): Promise<PlanResponse> {
  return request<PlanResponse>('/assistant/plan', {
    method: 'POST',
    body: JSON.stringify(payload),
    signal,
  })
}

/** 知识点闯关：基础题 + 知识点地图（本地规则）。 */
export function getPractice(videoId: string, signal?: AbortSignal): Promise<PracticeResponse> {
  return request<PracticeResponse>(`/videos/${enc(videoId)}/practice`, { signal })
}

/** 知识点闯关的“进阶题”（外接大模型 API，需联网，可能较慢）。 */
export function generatePracticeExtension(videoId: string, chapter: number, signal?: AbortSignal): Promise<PracticeQuestion> {
  return request<PracticeQuestion>(`/videos/${enc(videoId)}/practice/extension`, {
    method: 'POST',
    body: JSON.stringify({ chapter }),
    signal,
  })
}

/** 关键帧图片地址：rev 必填（按接口约定）。 */
export function frameImageUrl(videoId: string, frameId: string, rev: string): string {
  return apiUrl(
    `/videos/${enc(videoId)}/frames/${enc(frameId)}?rev=${enc(rev)}`,
  )
}

/**
 * 播放器 / 封面地址。优先使用后端返回的 media_url，缺失时回退到约定的媒体端点；
 * 带 ?v=active_rev 避免旧索引版本的缓存，非就绪状态不附加版本。
 */
export function mediaUrl(video: Pick<Video, 'id' | 'media_url' | 'active_rev'>): string {
  const stated = (video.media_url ?? '').trim()
  const base = stated || apiUrl(`/videos/${enc(video.id)}/media`)
  if (!video.active_rev) return base
  const sep = base.includes('?') ? '&' : '?'
  return `${base}${sep}v=${enc(video.active_rev)}`
}

export interface UploadOptions {
  onProgress?: (percent: number) => void
  signal?: AbortSignal
}

/**
 * 通过 XMLHttpRequest 上传本地 MP4：FormData 字段名固定为 `file`，
 * 以便拿到真实的上传进度（fetch 没有上传进度事件）。
 */
export function uploadVideo(file: File, options: UploadOptions = {}): Promise<UploadResponse> {
  return new Promise<UploadResponse>((resolve, reject) => {
    if (options.signal?.aborted) {
      reject(new DOMException('上传已取消', 'AbortError'))
      return
    }

    const xhr = new XMLHttpRequest()
    let settled = false
    const cleanup = () => {
      options.signal?.removeEventListener('abort', onSignalAbort)
    }
    const fail = (err: unknown) => {
      if (settled) return
      settled = true
      cleanup()
      reject(err)
    }
    const succeed = (value: UploadResponse) => {
      if (settled) return
      settled = true
      cleanup()
      resolve(value)
    }
    function onSignalAbort() {
      xhr.abort()
    }

    xhr.open('POST', apiUrl('/videos'))
    xhr.setRequestHeader('Accept', 'application/json')

    options.signal?.addEventListener('abort', onSignalAbort, { once: true })

    xhr.upload.onprogress = (event) => {
      if (settled) return
      if (event.lengthComputable && event.total > 0) {
        options.onProgress?.(Math.min(100, Math.max(0, Math.round((event.loaded / event.total) * 100))))
      }
    }

    xhr.onload = () => {
      const body = parseJson(xhr.responseText)
      if (xhr.status >= 200 && xhr.status < 300 && isRecord(body)) {
        if (typeof body.video_id === 'string' && typeof body.job_id === 'string') {
          options.onProgress?.(100)
          succeed({
            video_id: body.video_id,
            job_id: body.job_id,
            cache_hit: Boolean(body.cache_hit),
          })
          return
        }
      }
      fail(errorFromBody(xhr.status, body))
    }
    xhr.onerror = () => fail(networkError())
    xhr.onabort = () => fail(new DOMException('上传已取消', 'AbortError'))
    xhr.ontimeout = () =>
      fail(
        new ApiError('上传超时，请检查服务状态或稍后重试。', {
          code: 'UPLOAD_TIMEOUT',
          retryable: true,
          status: 0,
        }),
      )

    const form = new FormData()
    form.append('file', file, file.name)
    xhr.send(form)
  })
}
