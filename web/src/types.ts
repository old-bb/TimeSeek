/**
 * TimeSeek 前后端接口类型（字段形状以 `_analysis/handoff_pkg/contract.json` 为准）。
 * 所有时间均为整数毫秒；前端只在设置 <video>.currentTime 时除以 1000。
 * 后端在契约之外提供的可选扩展字段（实验页 / 失败任务）在这里声明为可选，缺失时页面不报错。
 */

export type SearchMode = 'keyword' | 'asr' | 'ocr' | 'fusion'
export type Channel = 'asr' | 'ocr'
export type JobState = 'queued' | 'processing' | 'ready' | 'failed' | 'interrupted'
export type JobStage = 'probe' | 'asr' | 'ocr' | 'index'
export type SearchStatus = 'ok' | 'weak' | 'empty'
export type MetricGroup = 'all' | 'exact' | 'paraphrase' | 'screen' | 'mixed' | 'absent'
export type QuestionType = Exclude<MetricGroup, 'all'>

export interface ApiErrorBody {
  code: string
  message: string
  retryable: boolean
}

export interface Health {
  version: string
  offline: boolean
  asr_ready: boolean
  ocr_ready: boolean
  embed_ready: boolean
  asr_device: string
  embed_device: string
  [key: string]: unknown
}

export interface UploadResponse {
  video_id: string
  job_id: string
  cache_hit: boolean
}

export interface Job {
  id: string
  video_id: string
  rev: string
  state: JobState
  stage: JobStage | null
  elapsed_ms: number
  error_code: string | null
  warnings: string[]
  retryable: boolean
  updated_at: string
  /** 后端扩展：中文可读的失败说明（有则优先展示）。 */
  error_message?: string | null
  /** 容错：不同实现可能使用的消息字段。 */
  message?: string | null
  detail?: string | null
  [key: string]: unknown
}

export interface Video {
  id: string
  name: string
  duration_ms: number
  active_rev: string | null
  channels: Channel[]
  media_url: string
  latest_job: Job
  created_at: string
}

export interface LibraryResponse {
  items: Video[]
}

export interface Utterance {
  unit_id: string
  start_ms: number
  end_ms: number
  text: string
}

export interface Frame {
  frame_id: string
  pts_ms: number
  end_ms: number
  image_url: string
  ocr_text: string | null
}

export interface Timeline {
  rev: string
  utterances: Utterance[]
  frames: Frame[]
}

export interface Scores {
  asr: number | null
  ocr: number | null
  final: number
}

export interface Hit {
  window_id: string
  start_ms: number
  end_ms: number
  anchor_ms: number
  seek_ms: number
  source: Channel
  unit_id: string
  frame_id: string | null
  asr_text: string | null
  ocr_text: string | null
  scores: Scores
}

export interface SearchRequest {
  query: string
  mode: SearchMode
  top_k: number
  rev?: string
}

export interface SearchResult {
  rev: string
  mode: SearchMode
  status: SearchStatus
  elapsed_ms: number
  hits: Hit[]
}

export interface Metric {
  mode: SearchMode
  group: MetricGroup
  n_positive: number
  n_absent: number
  hit_at_1: number | null
  hit_at_3: number | null
  false_accept: number | null
  positive_reject: number | null
  median_error_ms: number | null
  missing: number
  median_ms: number | null
  p95_ms: number | null
}

/** 实验逐题明细里的精简命中（后端扩展字段；不是完整 Hit，没有 scores 对象）。 */
export interface TrialHit {
  window_id: string
  anchor_ms: number
  seek_ms: number
  source: Channel
  score: number
  unit_id: string
  frame_id: string | null
  asr_text: string | null
  ocr_text: string | null
  [key: string]: unknown
}

export interface Trial {
  question_id: string
  query: string
  video_id: string
  rev: string
  mode: SearchMode
  hit1: boolean | null
  hit3: boolean | null
  top_anchor_ms: number | null
  status: SearchStatus
  /** 以下为后端扩展字段，均可选。 */
  type?: QuestionType | string | null
  intervals_ms?: Array<[number, number]> | null
  error_ms?: number | null
  latency_ms?: number | null
  video_alias?: string | null
  hits?: TrialHit[] | null
  [key: string]: unknown
}

export interface ExperimentThresholds {
  keyword: number | null
  asr: number | null
  ocr: number | null
  fusion: number | null
  [key: string]: unknown
}

export interface Experiment {
  state: 'empty' | 'ready'
  run_id: string | null
  created_at: string | null
  metrics: Metric[]
  trials: Trial[]
  /** 后端扩展字段（state=empty 时可能为 null/缺失）。 */
  thresholds?: ExperimentThresholds | null
  config?: Record<string, unknown> | null
  calibration?: Record<string, unknown> | null
  split?: string | null
  notes?: string[] | null
  summary?: unknown
  [key: string]: unknown
}
