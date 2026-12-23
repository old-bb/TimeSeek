import type {
  Channel,
  Hit,
  Job,
  JobStage,
  JobState,
  MetricGroup,
  QuestionType,
  SearchMode,
  SearchStatus,
  Trial,
  Video,
} from '../types'
import { firstFiniteNumber, pickText } from './format'

export const MODE_ORDER: SearchMode[] = ['keyword', 'asr', 'ocr', 'fusion']

export interface ModeMeta {
  label: string
  code: SearchMode
  desc: string
  tableDesc: string
}

export const MODE_META: Record<SearchMode, ModeMeta> = {
  keyword: {
    label: '关键词',
    code: 'keyword',
    desc: '字符二元组字面匹配，适合术语原词',
    tableDesc: '字面匹配',
  },
  asr: {
    label: '仅语音',
    code: 'asr',
    desc: '只用语音转写原话检索',
    tableDesc: '语音转写',
  },
  ocr: {
    label: '仅画面',
    code: 'ocr',
    desc: '只用关键帧里的画面文字检索',
    tableDesc: '画面文字',
  },
  fusion: {
    label: '语音+画面',
    code: 'fusion',
    desc: '两路证据融合排序（默认）',
    tableDesc: '语音 + 画面',
  },
}

export function isSearchMode(value: unknown): value is SearchMode {
  return typeof value === 'string' && (MODE_ORDER as string[]).includes(value)
}

export function modeLabel(mode: string): string {
  return isSearchMode(mode) ? MODE_META[mode].label : mode
}

export interface ChannelMeta {
  label: string
  full: string
  icon: string
}

export const CHANNEL_META: Record<Channel, ChannelMeta> = {
  asr: { label: '语音', full: '语音原话', icon: 'volume' },
  ocr: { label: '画面', full: '画面文字', icon: 'screen' },
}

export function isChannel(value: unknown): value is Channel {
  return value === 'asr' || value === 'ocr'
}

export function channelLabel(value: string): string {
  return isChannel(value) ? CHANNEL_META[value].label : value
}

export function normalizeChannels(channels: unknown): Channel[] {
  if (!Array.isArray(channels)) return []
  return channels.filter(isChannel)
}

export type Tone = 'neutral' | 'info' | 'ok' | 'warn' | 'danger' | 'evidence' | 'speech' | 'primary'

export const JOB_STATE_META: Record<JobState, { label: string; tone: Tone }> = {
  queued: { label: '排队中', tone: 'neutral' },
  processing: { label: '解析中', tone: 'info' },
  ready: { label: '已就绪', tone: 'ok' },
  failed: { label: '解析失败', tone: 'danger' },
  interrupted: { label: '已中断', tone: 'warn' },
}

export const TERMINAL_STATES: JobState[] = ['ready', 'failed', 'interrupted']

export function isTerminalState(state: string): boolean {
  return state === 'ready' || state === 'failed' || state === 'interrupted'
}

export function jobStateMeta(state: string): { label: string; tone: Tone } {
  return JOB_STATE_META[state as JobState] ?? { label: state || '未知状态', tone: 'neutral' }
}

export const JOB_STAGE_META: Record<JobStage, { label: string; code: JobStage }> = {
  probe: { label: '探测视频', code: 'probe' },
  asr: { label: '语音转写', code: 'asr' },
  ocr: { label: '画面文字识别', code: 'ocr' },
  index: { label: '建立索引', code: 'index' },
}

export function jobStageMeta(stage: string | null | undefined): { label: string; code: string } | null {
  if (!stage) return null
  return JOB_STAGE_META[stage as JobStage] ?? { label: stage, code: stage }
}

export const STATUS_META: Record<SearchStatus, { label: string; tone: Tone; icon: string; note: string }> = {
  ok: {
    label: '证据充分',
    tone: 'ok',
    icon: 'shield-check',
    note: '以下片段达到当前模式的证据阈值，可点击卡片回到原片核对。',
  },
  weak: {
    label: '弱证据 · 请核对原文',
    tone: 'warn',
    icon: 'alert-circle',
    note: '当前结果未达到「证据充分」标准（可能因该模式尚未校准，或最高分低于阈值）。以下仅为候选，不构成确定答案，请回看原视频核实。',
  },
  empty: {
    label: '无结果',
    tone: 'neutral',
    icon: 'search-x',
    note: '没有找到证据。',
  },
}

/** 任务失败码的中文兜底说明；后端提供 error_message 时优先显示后者。 */
export const JOB_ERROR_HINTS: Record<string, string> = {
  MODEL_NOT_READY: '解析所需的模型尚未就绪，请待模型加载完成后重试。',
  ASR_FAILED: '语音转写失败，请重试；若持续失败请查看服务端日志。',
  OCR_FAILED: '画面文字识别失败，可重试；若持续失败请查看服务端日志。',
  INDEX_FAILED: '索引构建失败，请重试。',
  NO_TEXT_CHANNELS: '没有从语音或画面中提取到可用文字，无法建立索引。',
  NO_AUDIO: '视频没有可用的音轨，无法进行语音转写。',
  NO_AUDIO_TRACK: '视频没有可用的音轨，无法进行语音转写。',
  DECODE_FAILED: '视频无法解码，请确认文件是完整可播放的 MP4。',
  PROBE_FAILED: '无法读取视频信息，请确认文件是完整可播放的 MP4。',
  UNSUPPORTED_FORMAT: '不支持该视频格式，请上传 MP4 文件。',
  TOO_LARGE: '文件超过大小限制，请压缩后重试。',
  INTERRUPTED: '解析任务被中断（服务可能重启），可以重试继续。',
  TIMEOUT: '解析超时，可以重试。',
}

export function jobErrorMessage(job: Job): string {
  const explicit = pickText(job.error_message, job.message, job.detail)
  if (explicit) return explicit
  const code = job.error_code ?? ''
  return JOB_ERROR_HINTS[code] ?? '解析任务未能完成，请重试；若持续失败请查看服务端日志。'
}

/** 检索请求失败的补充建议（接口 message 仍会原样展示）。 */
export function searchErrorHint(code: string | null | undefined): string {
  switch (code) {
    case 'NOT_READY':
      return '视频可能仍在解析，或索引暂不可用。请稍后重试；若持续出现，请返回视频库查看解析状态。'
    case 'CHANNEL_UNAVAILABLE':
      return '当前视频缺少该模式需要的通道，请切换到可用的模式（例如「关键词」或单通道的融合模式）。'
    case 'MODEL_NOT_READY':
    case 'SERVICE_UNAVAILABLE':
      return '检索模型尚未就绪，请稍等片刻后重试。'
    case 'NOT_FOUND':
      return '视频或索引版本不存在，请返回视频库重新打开。'
    case 'NETWORK_ERROR':
      return '请确认 TimeSeek 后端服务正在 127.0.0.1:8000 运行，然后重试。'
    case 'EMPTY_QUERY':
      return '请输入一个具体的问题或关键词。'
    default:
      return ''
  }
}

export const QUESTION_TYPE_ORDER: QuestionType[] = ['exact', 'paraphrase', 'screen', 'mixed', 'absent']

export const GROUP_META: Record<MetricGroup, { label: string; short: string; negative: boolean }> = {
  all: { label: '全部题目', short: '全部', negative: false },
  exact: { label: '原词题', short: '原词', negative: false },
  paraphrase: { label: '改述题', short: '改述', negative: false },
  screen: { label: '仅画面题', short: '仅画面', negative: false },
  mixed: { label: '混合题', short: '混合', negative: false },
  absent: { label: '无答案题', short: '无答案', negative: true },
}

export function isQuestionType(value: unknown): value is QuestionType {
  return typeof value === 'string' && (QUESTION_TYPE_ORDER as string[]).includes(value)
}

export function questionTypeLabel(value: string | null | undefined): string {
  if (!value) return '—'
  return isQuestionType(value) ? GROUP_META[value].short : value
}

export function normalizeQuestionType(value: unknown): QuestionType | null {
  return isQuestionType(value) ? value : null
}

/** 解析实验接口的 thresholds（容错：number / null / {threshold|value} 三种形态）。 */
export function normalizeThresholds(raw: unknown): Record<SearchMode, number | null> | null {
  if (raw === null || raw === undefined) return null
  if (typeof raw !== 'object') return null
  const source = raw as Record<string, unknown>
  const result = {} as Record<SearchMode, number | null>
  let found = false
  for (const mode of MODE_ORDER) {
    if (!(mode in source)) {
      result[mode] = null
      continue
    }
    const value = source[mode]
    found = true
    if (value === null || value === undefined) {
      result[mode] = null
    } else if (typeof value === 'number') {
      result[mode] = Number.isFinite(value) ? value : null
    } else if (typeof value === 'object') {
      const obj = value as Record<string, unknown>
      result[mode] = firstFiniteNumber(obj.threshold, obj.value, obj.t, obj.score, obj.min)
    } else {
      result[mode] = firstFiniteNumber(value)
    }
  }
  return found ? result : null
}

export function videoChannels(video: Pick<Video, 'channels'> | null | undefined): Channel[] {
  return normalizeChannels(video?.channels)
}

export function videoHasAsr(video: Pick<Video, 'channels'> | null | undefined): boolean {
  return videoChannels(video).includes('asr')
}

export function videoHasOcr(video: Pick<Video, 'channels'> | null | undefined): boolean {
  return videoChannels(video).includes('ocr')
}

const MODE_RANK: Record<string, number> = { keyword: 0, asr: 1, ocr: 2, fusion: 3 }

/** 逐题明细排序：同题四模式相邻（题号自然序 → 模式固定序）。 */
export function sortTrials(trials: Trial[]): Trial[] {
  return [...trials].sort((a, b) => {
    const q = String(a.question_id ?? '').localeCompare(String(b.question_id ?? ''), 'zh-CN', {
      numeric: true,
      sensitivity: 'base',
    })
    if (q !== 0) return q
    return (MODE_RANK[a.mode] ?? 9) - (MODE_RANK[b.mode] ?? 9)
  })
}

export function modeRank(mode: string): number {
  return MODE_RANK[mode] ?? 9
}

/** 当前结果中一条命中（证据卡）的稳定标识，用于选中态。 */
export function hitKey(hit: Hit): string {
  return [hit.window_id, hit.unit_id, hit.source, hit.anchor_ms].join('|')
}

/** 实验逐题明细里 TrialHit 的展示标识。 */
export function trialHitKey(hit: unknown, index: number): string {
  if (hit && typeof hit === 'object') {
    const item = hit as Record<string, unknown>
    return [item.window_id, item.unit_id, item.source, item.anchor_ms, index].join('|')
  }
  return `hit-${index}`
}
