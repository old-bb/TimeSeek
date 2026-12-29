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

/** 配套讲义（视频 → 一本书，严格抽取式） */
export interface HandoutAsrLine {
  unit_id: string
  start_ms: number
  end_ms: number
  time: string
  text: string
}

export interface HandoutChapter {
  index: number
  title: string
  time_range: string
  start_ms: number
  end_ms: number
  page: number
  frame_id: string | null
  image_rel?: string | null
  image_url: string | null
  ocr_lines: string[]
  asr: HandoutAsrLine[]
  quote_count: number
  session_note?: string
}

export interface HandoutSelfTest {
  id: string
  type: string
  type_cn: string
  query: string
  time_hints: string[]
  target_slide: number | null
  screen_terms: string[]
}

export interface Handout {
  video: {
    id: string
    name: string
    duration_ms: number
    rev: string
    config_hash: string
    channels: Channel[]
    alias: string
  }
  title: string
  kicker: string
  subtitle: string
  generated_at: string
  generated_label: string
  disclaimer: string
  meta: {
    n_pages: number
    n_asr: number
    n_questions: number
    duration_ms: number
    rev: string
    config_hash: string
    channels: Channel[]
  }
  toc: { index: number; title: string; time_range: string; start_ms: number }[]
  chapters: HandoutChapter[]
  loose_asr: HandoutAsrLine[]
  self_test: HandoutSelfTest[]
  source_note: string
}

/** AI 助教 · 多智能体评议（本地规则角色，不调用大模型） */
export type AgentTone = 'good' | 'warn' | 'bad' | 'info'

export interface AgentOpinion {
  id: string
  name: string
  role: string
  tone: AgentTone
  verdict_label: string
  summary: string
  findings: string[]
}

export interface AssistantEvidence {
  evidence_id: string
  video_id: string
  video_name: string
  anchor_ms: number
  start_ms: number
  end_ms: number
  time: string
  time_range: string
  source: Channel
  source_label: string
  text: string
  companion: string | null
  companion_label: string
  score: number
  scores: Record<string, number | null>
  status: SearchStatus
  window_id?: string | null
  unit_id?: string | null
  frame_id?: string | null
}

export interface StudentReview {
  verdict: 'supported' | 'partial' | 'unsupported' | 'unverifiable'
  verdict_label: string
  tone: AgentTone
  summary: string
  coverage: number
  question_recall: number
  has_citation: boolean
  missing_clauses: string[]
  unsupported_terms: string[]
  answer_length: number
}

export interface AssistantNextStep {
  chapter: number | null
  title: string
  time_range: string | null
  anchor_ms: number | null
  text: string
}

export interface QAResponse {
  mode: 'qa'
  query: string
  mode_used: SearchMode
  video_id: string | null
  generated_at: string
  generated_label: string
  policy: string
  caveats: string[]
  final: {
    verdict: string
    verdict_label: string
    tone: AgentTone
    answer: string
    citations: AssistantEvidence[]
    next_step: AssistantNextStep
    student_review: StudentReview | null
  }
  student_review: StudentReview | null
  evidence: AssistantEvidence[]
  per_video: { video_id: string; name: string; status: SearchStatus; hits: number; mode: SearchMode }[]
  agents: AgentOpinion[]
  consensus: string
  dissent: string[]
}

export interface QARequest {
  query: string
  video_id?: string
  student_answer?: string
  mode?: SearchMode
  top_k?: number
}

export interface PlanTask {
  chapter: number | null
  title: string
  time_range: string
  start_ms: number
  anchor_ms: number
  est_minutes: number
  actions: string[]
  self_test: { id: string; query: string; type_cn: string; time_hints: string[] }[]
}

export interface PlanDay {
  day: number
  title: string
  kind: 'study' | 'review'
  minutes: number
  tasks: PlanTask[]
  checkpoint: string
}

export interface PlanResponse {
  mode: 'plan'
  generated_at: string
  generated_label: string
  policy: string
  caveats: string[]
  params: { video_id: string; days: number; minutes_per_day: number; goal: string }
  video: { id: string; name: string; duration_ms: number; rev: string }
  goal: string
  final: {
    verdict: 'feasible' | 'tight'
    verdict_label: string
    tone: AgentTone
    summary: string
    total_estimated_minutes: number
    budget_minutes: number
    chapters: number
    days: number
    study_days: number
    review_days: number
    self_test_total: number
  }
  schedule: PlanDay[]
  agents: AgentOpinion[]
  consensus: string
  dissent: string[]
  handout: { title: string; meta: Handout['meta'] }
}

export interface PlanRequest {
  video_id?: string
  days: number
  minutes_per_day: number
  goal?: string
}

/** AI 助教 · 知识点闯关（基础题本地规则 + 进阶题外接大模型 API）。 */
export interface PracticeQuestion {
  id: string
  kind: 'base' | 'extension'
  type: 'choice' | 'judge'
  stem: string
  options: string[]
  answer: number
  basis: string
  basis_index: number
  explain: string
  source_time: string | null
  source_start_ms: number
  source_end_ms: number
  chapter?: number
  model?: string
  reported_model?: string
}

export interface PracticeSection {
  index: number
  title: string
  time_range: string | null
  start_ms: number
  end_ms: number
  knowledge_points: string[]
  questions: PracticeQuestion[]
}

export interface PracticeResponse {
  mode: 'practice'
  version: string
  generated_at: string
  generated_label: string
  title: string
  video: { id: string; name: string; duration_ms: number; rev: string }
  sections: PracticeSection[]
  extension: {
    enabled: boolean
    /** 外接 API 的 Key 是否已配置；旧接口/夹具可能没有这个字段。 */
    configured?: boolean
    provider?: string
    model: string
    label: string
  }
  policy: string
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
