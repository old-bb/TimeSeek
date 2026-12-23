#!/usr/bin/env node
/**
 * TimeSeek 前端「仅开发用」Mock 服务（不参与 Vite 打包，生产代码不引用本文件）。
 *
 * 作用：
 *   1. 在 127.0.0.1:8000 按接口契约返回样例数据（/api/health、/api/videos、/api/jobs、
 *      /api/videos/:id/{timeline,media,frames/:f,search,retry}、/api/experiments/latest）。
 *   2. 同时托管 web/dist（与 FastAPI 生产托管方式一致）：history 回退 index.html，并给页面注入
 *      「MOCK 演示数据」角标，提醒截图/演示不是真实评测。
 *   3. 视频文件直接复用仓库 samples/local/*.mp4 与 _work/media/slides 下的真实样片/PPT 帧
 *      （若样片尚未生成则退化为渐变占位 / 内置 SVG 关键帧）。
 *
 * 用法（在 web/ 目录）：
 *   node dev-mock-server.mjs                 # 默认 127.0.0.1:8000，实验页为 ready 样例
 *   MOCK_EXPERIMENTS=empty node dev-mock-server.mjs   # 实验页展示「尚未运行实验」空状态
 *   PORT=8001 node dev-mock-server.mjs       # 换端口（需同时改 vite 代理）
 *
 * 说明：所有样例指标均由本文件内的合成 trials 计算得到，只用于验证前端计算/展示逻辑，
 * 不是真实模型评测结果，也不写入任何后端数据目录。交付/联调真实后端前请关闭本进程。
 */

import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import { fileURLToPath } from 'node:url'

const WEB_DIR = path.dirname(fileURLToPath(import.meta.url))
const PROJECT_ROOT = path.resolve(WEB_DIR, '..')
const DIST_DIR = path.join(WEB_DIR, 'dist')
const SAMPLES_DIR = path.join(PROJECT_ROOT, 'samples', 'local')
const SLIDES_DIR = path.join(PROJECT_ROOT, '_work', 'media', 'slides')
const SCRIPTS_PATH = path.join(PROJECT_ROOT, '_work', 'media', 'scripts.json')
const MANIFEST_PATH = path.join(PROJECT_ROOT, 'samples', 'manifest.json')

const HOST = process.env.HOST || '127.0.0.1'
const PORT = Number(process.env.PORT || 8000)
const EXPERIMENTS_MODE = process.env.MOCK_EXPERIMENTS === 'empty' ? 'empty' : 'ready'
const MAX_UPLOAD_BYTES = 500 * 1024 * 1024

const MODES = ['keyword', 'asr', 'ocr', 'fusion']
const TYPE_ORDER = ['exact', 'paraphrase', 'screen', 'mixed', 'absent']
const MOCK_THRESHOLDS = { keyword: 0.16, asr: 0.55, ocr: 0.62, fusion: 0.62 }
const STEP_MS = 6000
const WINDOW_MS = 12000

/* ========================================================================== */
/* 小工具                                                                      */
/* ========================================================================== */

const round3 = (v) => Math.round(v * 1000) / 1000
const round4 = (v) => Math.round(v * 10000) / 10000
const clampInt = (v, lo, hi) => Math.max(lo, Math.min(hi, Math.round(v)))
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const pad2 = (n) => String(n).padStart(2, '0')
const nowIso = () => new Date().toISOString()

function readJsonSafe(filePath) {
  try {
    return JSON.parse(fs.readFileSync(filePath, 'utf8'))
  } catch {
    return null
  }
}

function hashString(value) {
  let hash = 2166136261
  for (let i = 0; i < value.length; i += 1) {
    hash ^= value.charCodeAt(i)
    hash = Math.imul(hash, 16777619)
  }
  return hash >>> 0
}

function mulberry32(seed) {
  let a = seed >>> 0
  return function next() {
    a |= 0
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/* ========================================================================== */
/* 内容包：从真实样片脚本（scripts.json）+ manifest 构建字幕 / 关键帧 / 时长     */
/* ========================================================================== */

const scripts = readJsonSafe(SCRIPTS_PATH)
const manifest = readJsonSafe(MANIFEST_PATH)
const bootAt = Date.now()
const isoAgo = (ms) => new Date(bootAt - ms).toISOString()

function estimateNarrationMs(text) {
  const chars = Array.from(String(text || '').replace(/\s+/g, '')).length
  return Math.max(1200, chars * 195)
}

/** 把一段旁白切成 1–2 条字幕（按句号 / 逗号近似 TTS 停顿），时间按字数比例分配。 */
function splitNarration(text) {
  const sentences = String(text || '')
    .split(/(?<=[。！？!?])/u)
    .map((s) => s.trim())
    .filter(Boolean)
  const out = []
  for (const sentence of sentences) {
    const chars = Array.from(sentence)
    if (chars.length <= 30) {
      out.push(sentence)
      continue
    }
    const commas = []
    chars.forEach((char, index) => {
      if ('，,；;'.includes(char) && index > 7 && index < chars.length - 9) commas.push(index)
    })
    if (!commas.length) {
      out.push(sentence)
      continue
    }
    const middle = chars.length / 2
    const cut = commas.reduce(
      (best, index) => (Math.abs(index - middle) < Math.abs(best - middle) ? index : best),
      commas[0],
    )
    out.push(chars.slice(0, cut + 1).join('').trim(), chars.slice(cut + 1).join('').trim())
  }
  return out.filter(Boolean)
}

function buildPack(key) {
  const script = scripts?.videos?.[key]
  if (!script || !Array.isArray(script.slides) || !script.slides.length) return null
  const man = manifest?.videos?.[key]
  const mslides = Array.isArray(man?.slides) ? man.slides : []
  const slides = script.slides
  const estimates = slides.map(
    (slide) => Math.max(7000, estimateNarrationMs(slide.narration || '') + 2800),
  )

  let cursor = 0
  const frames = slides.map((slide, index) => {
    const ms = mslides[index]
    let start
    let end
    if (ms && Number.isFinite(ms.start_ms) && Number.isFinite(ms.end_ms)) {
      start = ms.start_ms
      end = ms.end_ms
    } else {
      start = cursor
      end = cursor + estimates[index]
      cursor = end
    }
    const lines = [
      String(slide.title || '').trim(),
      ...(Array.isArray(slide.bullets)
        ? slide.bullets.map((b) => String((b && typeof b === 'object' ? b.text : b) || '').trim())
        : []),
    ].filter(Boolean)
    return {
      frame_id: `f${pad2(index + 1)}`,
      pts_ms: Math.round(start),
      end_ms: Math.round(end),
      ocr_text: lines.join('\n'),
      slideIndex: index + 1,
      narration: String(slide.narration || '').trim(),
      mslide: ms || null,
    }
  })
  if (!frames.length) return null

  let duration = Number(man?.duration_ms)
  if (!Number.isFinite(duration) || duration <= 0) duration = frames[frames.length - 1].end_ms
  duration = Math.max(duration, frames[frames.length - 1].end_ms)
  if (frames[frames.length - 1].end_ms < duration) frames[frames.length - 1].end_ms = duration

  const utterances = []
  let uid = 0
  for (const frame of frames) {
    const text = frame.narration
    if (!text) continue
    const ms = frame.mslide
    let narrStart
    let narrDur
    if (ms && Number.isFinite(ms.narration_start_ms)) {
      narrStart = ms.narration_start_ms
      narrDur = Number.isFinite(ms.narration_ms)
        ? ms.narration_ms
        : estimateNarrationMs(text)
    } else {
      narrStart = frame.pts_ms + 300
      narrDur = Math.min(
        Math.max(1200, estimateNarrationMs(text)),
        Math.max(1400, frame.end_ms - frame.pts_ms - 700),
      )
    }
    const segments = splitNarration(text)
    const totalChars =
      segments.reduce((sum, segment) => sum + Math.max(1, Array.from(segment).length), 0) || 1
    let acc = 0
    for (const segment of segments) {
      const chars = Math.max(1, Array.from(segment).length)
      const segStart = narrStart + (acc / totalChars) * narrDur
      acc += chars
      const segEnd = narrStart + (acc / totalChars) * narrDur
      uid += 1
      utterances.push({
        unit_id: `u${pad2(uid)}`,
        start_ms: Math.round(segStart),
        end_ms: Math.round(
          Math.min(frame.end_ms - 40, Math.max(segStart + 240, segEnd)),
        ),
        text: segment,
      })
    }
  }
  return { key, duration: Math.round(duration), frames, utterances }
}

const packs = {}
for (const key of ['demo', 'lecture_main', 'blind_test', 'new_demo']) {
  const pack = buildPack(key)
  if (pack) packs[key] = pack
}

const DEMO_DURATION = packs.demo?.duration ?? 90000

function packFor(video) {
  return packs[video.contentKey] ?? packs.demo ?? null
}

function publicTimeline(video, rev) {
  const pack = packFor(video)
  if (!pack) return { rev, utterances: [], frames: [] }
  return {
    rev,
    utterances: pack.utterances.map((item) => ({
      unit_id: item.unit_id,
      start_ms: item.start_ms,
      end_ms: item.end_ms,
      text: item.text,
    })),
    frames: pack.frames.map((frame) => ({
      frame_id: frame.frame_id,
      pts_ms: frame.pts_ms,
      end_ms: frame.end_ms,
      image_url: `/api/videos/${encodeURIComponent(video.id)}/frames/${encodeURIComponent(frame.frame_id)}?rev=${encodeURIComponent(rev)}`,
      ocr_text: frame.ocr_text,
    })),
  }
}

/* ========================================================================== */
/* 检索（mock 规则：关键词 Jaccard + 轻量语义意图，仅用于产生合理的演示结果）   */
/* ========================================================================== */

const INTENTS = [
  {
    id: 'overfit',
    weight: 0.62,
    triggers: ['训练变好', '变好了', '新数据', '更差', '变差', '换一批', '误差', '过拟合', '泛化', '记住', '记不住', '死记硬背', '训练误差'],
    terms: ['过拟合', '训练', '误差', '样本', '数据', '变差', '泛化', '记住'],
    strong: ['过拟合', '误差', '记住', '变差', '泛化'],
  },
  {
    id: 'early',
    weight: 0.62,
    triggers: ['early', '早停', '耐心值', 'patience', 'stopping', '停止训练', '停下来'],
    terms: ['早停', 'early', 'stopping', '耐心值', 'patience', '停止'],
  },
  {
    id: 'val',
    weight: 0.62,
    triggers: ['验证集', '验证', '留出', '留下', '不参与训练', '检查模型', '没见过的数据'],
    terms: ['验证集', '验证', '留出', '不参与训练', '新数据', '独立测试', '检查模型', '没见过的数据'],
  },
  {
    id: 'keep',
    weight: 0.62,
    triggers: ['保留', '哪一版', '没再提升', '最好', '版本', '检查点', 'checkpoint', '保存', '最佳'],
    terms: ['保留', '验证', '最好', '版本', '检查点', '独立测试', '连续', '最终'],
  },
  {
    id: 'eval',
    weight: 0.62,
    triggers: ['测试集', '独立测试', '最终评估', '泛化误差', '只测一次'],
    terms: ['测试集', '独立测试', '最终评估', '评估', '一次'],
  },
  {
    id: 'compress',
    weight: 0.62,
    triggers: ['压缩', '蒸馏', '剪枝', '量化', '软标签', '温度', 'teacher', 'student', 'pruning', 'int8', 'fp32', '小模型'],
    terms: ['压缩', '蒸馏', '剪枝', '量化', '软标签', '温度', '教师', '学生', 'pruning', 'int8', 'fp32', '模型'],
  },
  {
    id: 'metrics',
    weight: 0.62,
    triggers: ['召回率', '精确率', '准确率', '混淆矩阵', 'f1', 'precision', 'recall', 'accuracy'],
    terms: ['召回率', '精确率', '准确率', '混淆矩阵', 'f1', 'precision', 'recall', 'accuracy'],
  },
  {
    id: 'regularization',
    weight: 0.62,
    triggers: ['正则化', 'l2', 'l1', 'dropout', '惩罚', '权重衰减', '数据增强'],
    terms: ['正则化', 'l2', 'l1', 'dropout', '惩罚', '权重', '数据增强'],
  },
  {
    id: 'attention',
    weight: 0.62,
    triggers: ['transformer', '注意力', 'attention', '词袋', '词向量', '文本表示', '编码器', '解码器'],
    terms: ['transformer', '注意力', 'attention', '词袋', '词向量', '文本表示', '编码器', '解码器'],
  },
]

function normalizeText(value) {
  return String(value || '')
    .toLowerCase()
    .replace(/[\s\p{P}\p{S}]+/gu, '')
}

function bigramSet(text) {
  const set = new Set()
  const chars = Array.from(text)
  if (chars.length === 1) set.add(chars[0])
  for (let i = 0; i < chars.length - 1; i += 1) set.add(chars[i] + chars[i + 1])
  return set
}

function jaccard(queryNorm, textNorm) {
  const a = bigramSet(queryNorm)
  const b = bigramSet(textNorm)
  if (!a.size || !b.size) return 0
  let inter = 0
  for (const gram of a) if (b.has(gram)) inter += 1
  return inter / (a.size + b.size - inter)
}

function semanticScore(queryNorm, text) {
  const textNorm = normalizeText(text)
  if (!queryNorm || !textNorm) return 0
  const qSet = bigramSet(queryNorm)
  const tSet = bigramSet(textNorm)
  let inter = 0
  for (const gram of qSet) if (tSet.has(gram)) inter += 1
  const containment = qSet.size ? inter / qSet.size : 0
  let bonus = 0
  for (const intent of INTENTS) {
    if (!intent.triggers.some((trigger) => queryNorm.includes(trigger))) continue
    let hits = 0
    for (const term of intent.terms) if (textNorm.includes(term)) hits += 1
    if (hits > 0) bonus += intent.weight * Math.min(1, hits / Math.min(3, intent.terms.length))
    if (intent.strong?.some((term) => textNorm.includes(term))) bonus += 0.14
  }
  let score = 0.55 * containment + bonus
  if (bonus === 0) score = Math.min(score, 0.35)
  return Math.min(0.98, score)
}

function buildUnits(timeline) {
  const units = []
  for (const item of timeline.utterances) {
    units.push({
      kind: 'asr',
      unitId: item.unit_id,
      frameId: null,
      text: item.text || '',
      start: item.start_ms,
      end: item.end_ms,
      anchor: item.start_ms,
    })
  }
  for (const frame of timeline.frames) {
    units.push({
      kind: 'ocr',
      unitId: `o-${frame.frame_id}`,
      frameId: frame.frame_id,
      text: frame.ocr_text || '',
      start: frame.pts_ms,
      end: frame.end_ms,
      anchor: frame.pts_ms,
    })
  }
  return units
}

function buildWindows(duration) {
  const windows = []
  let start = 0
  let index = 0
  while (start < duration) {
    const end = Math.min(start + WINDOW_MS, duration)
    windows.push({ index, windowId: `w${pad2(index)}`, start, end })
    if (end >= duration) break
    start += STEP_MS
    index += 1
  }
  return windows
}

function windowFor(anchor, windows) {
  let chosen = windows[0]
  for (const win of windows) {
    if (win.start <= anchor) chosen = win
    else break
  }
  return chosen
}

function midpointOf(unit) {
  return (unit.start + unit.end) / 2
}

function unitInWindow(unit, win) {
  if (unit.kind === 'asr') {
    const mid = midpointOf(unit)
    return mid >= win.start && mid < win.end
  }
  return unit.start < win.end && unit.end > win.start
}

function pickContext(units, win, kind) {
  return units.find((unit) => unit.kind === kind && unitInWindow(unit, win)) ?? null
}

function bestInWindow(units, win, kind, queryNorm) {
  let best = null
  let bestScore = -1
  for (const unit of units) {
    if (unit.kind !== kind || !unitInWindow(unit, win)) continue
    const score = semanticScore(queryNorm, unit.text)
    if (
      score > bestScore + 1e-9 ||
      (Math.abs(score - bestScore) <= 1e-9 && best && unit.start < best.start)
    ) {
      best = unit
      bestScore = score
    }
  }
  return best ? { unit: best, score: bestScore } : null
}

function finalizeHits(candidates, topK) {
  candidates.sort(
    (a, b) =>
      b.rawFinal - a.rawFinal ||
      a.anchor_ms - b.anchor_ms ||
      a.start_ms - b.start_ms ||
      (a.source === 'asr' ? -1 : 1),
  )
  const kept = []
  for (const candidate of candidates) {
    const sameUnit = kept.some((item) => item.primary.unitId === candidate.primary.unitId)
    const near = kept.some((item) => Math.abs(item.anchor_ms - candidate.anchor_ms) < 8000)
    if (sameUnit || near) continue
    kept.push(candidate)
    if (kept.length >= topK) break
  }
  return kept
}

function stripCandidate(candidate) {
  return {
    window_id: candidate.window_id,
    start_ms: candidate.start_ms,
    end_ms: candidate.end_ms,
    anchor_ms: candidate.anchor_ms,
    seek_ms: candidate.seek_ms,
    source: candidate.source,
    unit_id: candidate.unit_id,
    frame_id: candidate.frame_id,
    asr_text: candidate.asr_text,
    ocr_text: candidate.ocr_text,
    scores: candidate.scores,
  }
}

function makeSearchResult(video, timeline, query, mode, topK) {
  const queryNorm = normalizeText(query)
  const units = buildUnits(timeline)
  const windows = buildWindows(video.duration_ms)
  const asrUnits = units.filter((unit) => unit.kind === 'asr')
  const ocrUnits = units.filter((unit) => unit.kind === 'ocr')
  const hasAsr = asrUnits.length > 0
  const hasOcr = ocrUnits.length > 0
  const candidates = []

  if (mode === 'keyword') {
    for (const unit of units) {
      const score = jaccard(queryNorm, normalizeText(unit.text))
      if (score <= 0) continue
      const win = windowFor(unit.anchor, windows)
      const anchor = unit.kind === 'asr' ? unit.start : Math.max(unit.start, win.start)
      const context = pickContext(units, win, unit.kind === 'asr' ? 'ocr' : 'asr')
      candidates.push({
        window_id: win.windowId,
        start_ms: win.start,
        end_ms: win.end,
        anchor_ms: clampInt(anchor, 0, video.duration_ms),
        seek_ms: Math.max(0, clampInt(anchor, 0, video.duration_ms) - 1000),
        source: unit.kind,
        unit_id: unit.unitId,
        frame_id: unit.kind === 'ocr' ? unit.frameId : null,
        asr_text: unit.kind === 'asr' ? unit.text : context?.text ?? null,
        ocr_text: unit.kind === 'ocr' ? unit.text : context?.text ?? null,
        scores: { asr: null, ocr: null, final: round3(score) },
        rawFinal: score,
        primary: unit,
      })
    }
  } else if (mode === 'asr') {
    for (const unit of asrUnits) {
      const score = semanticScore(queryNorm, unit.text)
      if (score < 0.05) continue
      const win = windowFor(unit.start, windows)
      const context = pickContext(units, win, 'ocr')
      candidates.push({
        window_id: win.windowId,
        start_ms: win.start,
        end_ms: win.end,
        anchor_ms: clampInt(unit.start, 0, video.duration_ms),
        seek_ms: Math.max(0, clampInt(unit.start, 0, video.duration_ms) - 1000),
        source: 'asr',
        unit_id: unit.unitId,
        frame_id: null,
        asr_text: unit.text,
        ocr_text: context?.text ?? null,
        scores: { asr: round3(score), ocr: null, final: round3(score) },
        rawFinal: score,
        primary: unit,
      })
    }
  } else if (mode === 'ocr') {
    for (const unit of ocrUnits) {
      const score = semanticScore(queryNorm, unit.text)
      if (score < 0.05) continue
      const win = windowFor(unit.start, windows)
      const anchor = Math.max(unit.start, win.start)
      const context = pickContext(units, win, 'asr')
      candidates.push({
        window_id: win.windowId,
        start_ms: win.start,
        end_ms: win.end,
        anchor_ms: clampInt(anchor, 0, video.duration_ms),
        seek_ms: Math.max(0, clampInt(anchor, 0, video.duration_ms) - 1000),
        source: 'ocr',
        unit_id: unit.unitId,
        frame_id: unit.frameId,
        asr_text: context?.text ?? null,
        ocr_text: unit.text,
        scores: { asr: null, ocr: round3(score), final: round3(score) },
        rawFinal: score,
        primary: unit,
      })
    }
  } else {
    for (const win of windows) {
      const a = hasAsr ? bestInWindow(asrUnits, win, 'asr', queryNorm) : null
      const o = hasOcr ? bestInWindow(ocrUnits, win, 'ocr', queryNorm) : null
      if (!a && !o) continue
      const A = a ? a.score : null
      const O = o ? o.score : null
      const fused =
        A !== null && O !== null ? 0.8 * Math.max(A, O) + 0.2 * Math.min(A, O) : A ?? O ?? 0
      if (fused < 0.03) continue
      let source
      let primary
      let anchor
      if (A !== null && O !== null) {
        if (A >= O) {
          source = 'asr'
          primary = a.unit
          anchor = a.unit.start
        } else {
          source = 'ocr'
          primary = o.unit
          anchor = Math.max(o.unit.start, win.start)
        }
      } else if (A !== null) {
        source = 'asr'
        primary = a.unit
        anchor = a.unit.start
      } else {
        source = 'ocr'
        primary = o.unit
        anchor = Math.max(o.unit.start, win.start)
      }
      const anchorMs = clampInt(anchor, 0, video.duration_ms)
      candidates.push({
        window_id: win.windowId,
        start_ms: win.start,
        end_ms: win.end,
        anchor_ms: anchorMs,
        seek_ms: Math.max(0, anchorMs - 1000),
        source,
        unit_id: primary.unitId,
        frame_id: source === 'ocr' ? primary.frameId : null,
        asr_text: a ? a.unit.text : null,
        ocr_text: o ? o.unit.text : null,
        scores: {
          asr: A !== null ? round3(A) : null,
          ocr: O !== null ? round3(O) : null,
          final: round3(fused),
        },
        rawFinal: fused,
        primary,
      })
    }
  }

  const kept = finalizeHits(candidates, topK)
  const hits = kept.map(stripCandidate)
  const topScore = kept.length ? kept[0].rawFinal : 0
  const status = kept.length === 0 ? 'empty' : topScore >= MOCK_THRESHOLDS[mode] ? 'ok' : 'weak'
  const baseElapsed = { keyword: 9, asr: 61, ocr: 68, fusion: 92 }[mode]
  return {
    rev: video.active_rev,
    mode,
    status,
    elapsed_ms: baseElapsed + (hashString(`${query}|${mode}`) % 19),
    hits,
  }
}

/* ========================================================================== */
/* 实验页 mock：30 题 × 4 模式合成 trials，再由同一份 trials 精确计算所有指标     */
/* ========================================================================== */

const QUESTION_BANK = [
  { id: 'q01', type: 'exact', query: '留出来的样本参与训练吗', intervals: [[0, 20000]] },
  { id: 'q02', type: 'exact', query: '训练误差还在下降时，换一批样本会怎样', intervals: [[20000, 45000]] },
  { id: 'q03', type: 'exact', query: '模型可能记住了什么', intervals: [[20000, 45000]] },
  { id: 'q04', type: 'exact', query: '连续几轮没有改善时应该保留哪个版本', intervals: [[65000, 90000]] },
  { id: 'q05', type: 'exact', query: '最后还要再做什么测试', intervals: [[65000, 90000]] },
  { id: 'q06', type: 'exact', query: '请记下这项方法的什么和什么', intervals: [[45000, 65000]] },
  { id: 'q07', type: 'paraphrase', query: '为什么训练误差在降，换一批数据却变差', intervals: [[20000, 45000]] },
  { id: 'q08', type: 'paraphrase', query: '模型没再提升时应该保留哪一版', intervals: [[65000, 90000]] },
  { id: 'q09', type: 'paraphrase', query: '留一批样本不参与训练有什么用', intervals: [[0, 20000]] },
  { id: 'q10', type: 'paraphrase', query: '模型可能只是死记硬背了训练数据，怎么办', intervals: [[20000, 45000]] },
  { id: 'q11', type: 'paraphrase', query: '老师提醒要记下屏幕上的哪两个信息', intervals: [[45000, 65000]] },
  { id: 'q12', type: 'paraphrase', query: '怎么判断模型在新数据上表现好不好', intervals: [[0, 20000]] },
  { id: 'q13', type: 'screen', query: 'Early Stopping', intervals: [[45000, 65000]] },
  { id: 'q14', type: 'screen', query: '耐心值 patience = 5', intervals: [[45000, 65000]] },
  { id: 'q15', type: 'screen', query: '过拟合：训练误差降，验证误差先降后升', intervals: [[20000, 45000]] },
  { id: 'q16', type: 'screen', query: '测试集只用于最终评估', intervals: [[65000, 90000]] },
  { id: 'q17', type: 'screen', query: '屏幕上的操作回顾列了哪几件事', intervals: [[65000, 90000]] },
  { id: 'q18', type: 'screen', query: '看的是没见过的数据，而不是训练分数', intervals: [[0, 20000]] },
  { id: 'q19', type: 'mixed', query: '在哪里提示记下早停方法的英文名称和参数', intervals: [[45000, 65000]] },
  { id: 'q20', type: 'mixed', query: '哪一页显示耐心值 5', intervals: [[45000, 65000]] },
  { id: 'q21', type: 'mixed', query: '屏幕上的早停对应哪个英文术语', intervals: [[45000, 65000]] },
  { id: 'q22', type: 'mixed', query: '结合画面和讲解，早停要设置什么参数', intervals: [[45000, 65000]] },
  { id: 'q23', type: 'mixed', query: '课件和老师都提到的验证样本有什么用', intervals: [[0, 20000]] },
  { id: 'q24', type: 'mixed', query: '老师说的独立测试在屏幕上哪一页', intervals: [[65000, 90000]] },
  { id: 'q25', type: 'absent', query: '校园停车费是多少', intervals: [] },
  { id: 'q26', type: 'absent', query: '食堂几点开门', intervals: [] },
  { id: 'q27', type: 'absent', query: '期末考试占总评多少分', intervals: [] },
  { id: 'q28', type: 'absent', query: '图书馆怎么预约座位', intervals: [] },
  { id: 'q29', type: 'absent', query: '这门课有几个学分', intervals: [] },
  { id: 'q30', type: 'absent', query: '下周作业的提交截止时间', intervals: [] },
]

function nearestUtterance(anchor) {
  const pack = packs.demo
  if (!pack || !pack.utterances.length) return null
  let best = null
  let bestDist = Infinity
  for (const item of pack.utterances) {
    const mid = (item.start_ms + item.end_ms) / 2
    const dist = Math.abs(mid - anchor)
    if (dist < bestDist) {
      best = item
      bestDist = dist
    }
  }
  return best
}

function nearestFrame(anchor) {
  const pack = packs.demo
  if (!pack || !pack.frames.length) return null
  const containing = pack.frames.find((frame) => anchor >= frame.pts_ms && anchor < frame.end_ms)
  if (containing) return containing
  let best = pack.frames[0]
  let bestDist = Infinity
  for (const frame of pack.frames) {
    const dist = Math.abs(frame.pts_ms - anchor)
    if (dist < bestDist) {
      best = frame
      bestDist = dist
    }
  }
  return best
}

function makeTrialHit(anchor, source, score) {
  const anchorMs = clampInt(anchor, 0, DEMO_DURATION - 1000)
  const windows = buildWindows(DEMO_DURATION)
  const win = windowFor(anchorMs, windows)
  const utterance = nearestUtterance(anchorMs)
  const frame = nearestFrame(anchorMs)
  return {
    window_id: win.windowId,
    anchor_ms: anchorMs,
    seek_ms: Math.max(0, anchorMs - 1000),
    source,
    score: round3(Math.max(0.18, score)),
    unit_id: source === 'ocr' ? `o-${frame?.frame_id ?? 'f01'}` : utterance?.unit_id ?? 'u01',
    frame_id: source === 'ocr' ? frame?.frame_id ?? 'f01' : null,
    asr_text: source === 'asr' ? utterance?.text ?? null : null,
    ocr_text: source === 'ocr' ? frame?.ocr_text ?? null : null,
  }
}

function distanceToIntervals(anchor, intervals) {
  if (!intervals.length) return null
  if (intervals.some(([start, end]) => anchor >= start && anchor < end)) return 0
  let best = Infinity
  for (const [start, end] of intervals) {
    if (anchor < start) best = Math.min(best, start - anchor)
    else if (anchor >= end) best = Math.min(best, anchor - end)
  }
  return Number.isFinite(best) ? Math.round(best) : null
}

function median(values) {
  if (!values.length) return null
  const sorted = [...values].sort((a, b) => a - b)
  const mid = Math.floor(sorted.length / 2)
  const value =
    sorted.length % 2 === 1 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2
  return Math.round(value * 10) / 10
}

function p95(values) {
  if (!values.length) return null
  const sorted = [...values].sort((a, b) => a - b)
  const index = Math.min(sorted.length - 1, Math.ceil(0.95 * sorted.length) - 1)
  return Math.round(sorted[index] * 10) / 10
}

const TYPE_ADJUST = {
  keyword: { exact: 0.06, paraphrase: -0.18, screen: -0.04, mixed: -0.04 },
  asr: { exact: 0.06, paraphrase: -0.02, screen: -0.2, mixed: 0.0 },
  ocr: { exact: -0.04, paraphrase: -0.1, screen: 0.24, mixed: 0.05 },
  fusion: { exact: 0.04, paraphrase: 0.02, screen: 0.08, mixed: 0.1 },
}
const HIT1_BASE = { keyword: 0.4, asr: 0.56, ocr: 0.5, fusion: 0.72 }
const P_OK_BASE = { keyword: 0.46, asr: 0.62, ocr: 0.54, fusion: 0.78 }

function chooseSource(mode, type, rng) {
  if (mode === 'asr') return 'asr'
  if (mode === 'ocr') return 'ocr'
  if (mode === 'keyword') return rng() < 0.35 ? 'ocr' : 'asr'
  if (type === 'screen') return 'ocr'
  if (type === 'mixed') return rng() < 0.5 ? 'ocr' : 'asr'
  if (type === 'absent') return rng() < 0.5 ? 'ocr' : 'asr'
  return rng() < 0.2 ? 'ocr' : 'asr'
}

function buildExperiment() {
  const trials = []
  for (const question of QUESTION_BANK) {
    const isAbsent = question.type === 'absent'
    for (const mode of MODES) {
      const rng = mulberry32(hashString(`${mode}|${question.id}|timeseek-mock-v2`))
      let status = 'empty'
      let hit1 = false
      let hit3 = false
      let topAnchor = null
      let errorMs = null
      let anchors = []

      if (isAbsent) {
        const absentIndex = Number(question.id.slice(1)) - 25
        const falseAccepts = {
          keyword: [true, false, true, false, false, false],
          asr: [false, true, false, false, false, false],
          ocr: [false, false, false, true, false, false],
          fusion: [false, false, false, false, false, false],
        }[mode]
        status = falseAccepts[absentIndex] ? 'ok' : rng() < 0.58 ? 'weak' : 'empty'
        if (status !== 'empty') {
          const count = 1 + Math.floor(rng() * 2) + (status === 'ok' ? 1 : 0)
          anchors = []
          for (let i = 0; i < Math.min(3, count); i += 1) {
            anchors.push(clampInt(1200 + rng() * (DEMO_DURATION - 3200), 1000, DEMO_DURATION - 1500))
          }
          topAnchor = anchors[0] ?? null
        }
      } else {
        const p1 = Math.max(
          0.08,
          Math.min(0.95, HIT1_BASE[mode] + (TYPE_ADJUST[mode][question.type] ?? 0)),
        )
        const p3 = Math.min(0.97, p1 + 0.16)
        const okDraw = rng()
        const emptyDraw = rng()
        const hit1Draw = rng()
        const hit3Draw = rng()
        let pOk = P_OK_BASE[mode]
        if (question.type === 'screen' && (mode === 'ocr' || mode === 'fusion')) pOk += 0.07
        if (okDraw < pOk) status = 'ok'
        else status = emptyDraw < 0.22 ? 'empty' : 'weak'

        if (status !== 'empty') {
          const [start, end] = question.intervals[0]
          const inside = () =>
            clampInt(start + (end - start) * (0.12 + rng() * 0.58), start + 50, end - 250)
          const outside = () => {
            for (let attempt = 0; attempt < 12; attempt += 1) {
              let candidate
              if ((start >= 9000 && rng() < 0.5) || end >= DEMO_DURATION - 7000) {
                candidate = start - 2500 - rng() * Math.max(1500, start - 3500)
              } else {
                candidate = end + 2500 + rng() * Math.max(1200, Math.min(8000, DEMO_DURATION - end - 2500))
              }
              candidate = clampInt(candidate, 600, DEMO_DURATION - 1300)
              if (candidate < start - 350 || candidate > end + 350) return candidate
            }
            return clampInt(end + 3500, 600, DEMO_DURATION - 1300)
          }
          const wantHit1 = hit1Draw < p1
          const wantHit3 = wantHit1 || hit3Draw < p3
          anchors = []
          if (wantHit1) anchors.push(inside())
          else anchors.push(outside())
          if (wantHit3 && !wantHit1) anchors.push(inside())
          const targetCount = Math.min(3, 1 + Math.floor(rng() * 2 + (wantHit3 ? 1 : 0)))
          while (anchors.length < targetCount) {
            if (!wantHit3) anchors.push(outside())
            else anchors.push(rng() < 0.35 ? inside() : outside())
          }
          if (!wantHit1 && anchors.some((a, idx) => idx === 0 && a >= start && a < end)) {
            anchors[0] = outside()
          }
          if (!wantHit3) {
            anchors = anchors.map((a) => (a >= start && a < end ? outside() : a))
          }
          anchors = anchors.map((a) => clampInt(a, 600, DEMO_DURATION - 1300))
          topAnchor = anchors[0] ?? null
          hit1 = anchors.length > 0 && anchors[0] >= start && anchors[0] < end
          hit3 = anchors.slice(0, 3).some((a) => a >= start && a < end)
          errorMs = hit1 ? 0 : distanceToIntervals(anchors[0], question.intervals)
        }
      }

      const baseLatency = { keyword: 7, asr: 52, ocr: 58, fusion: 82 }[mode]
      const spread = { keyword: 10, asr: 30, ocr: 36, fusion: 42 }[mode]
      const latencyMs = Math.round(baseLatency + rng() * spread)
      const baseScore = Math.min(0.98, 0.48 + rng() * 0.42 + (hit1 ? 0.07 : 0))
      const hits = anchors.map((anchor, index) =>
        makeTrialHit(
          anchor,
          chooseSource(mode, question.type, rng),
          Math.max(0.2, baseScore - index * 0.075),
        ),
      )
      trials.push({
        question_id: question.id,
        query: question.query,
        video_id: 'demo-90s',
        video_alias: 'demo',
        rev: 'r1',
        mode,
        hit1,
        hit3,
        top_anchor_ms: topAnchor,
        status,
        type: question.type,
        intervals_ms: question.intervals,
        error_ms: errorMs,
        latency_ms: latencyMs,
        hits,
      })
    }
  }

  const groups = ['all', ...TYPE_ORDER]
  const metrics = []
  for (const group of groups) {
    for (const mode of MODES) {
      const rows = trials.filter(
        (trial) => trial.mode === mode && (group === 'all' || trial.type === group),
      )
      const positive = rows.filter((trial) => trial.type !== 'absent')
      const absent = rows.filter((trial) => trial.type === 'absent')
      const nP = positive.length
      const nA = absent.length
      const ratio = (numerator, denominator) =>
        denominator > 0 ? round4(numerator / denominator) : null
      const errors = positive
        .filter((trial) => trial.top_anchor_ms !== null && trial.error_ms !== null)
        .map((trial) => trial.error_ms)
      const latencies = rows
        .map((trial) => trial.latency_ms)
        .filter((value) => typeof value === 'number')
      metrics.push({
        mode,
        group,
        n_positive: nP,
        n_absent: nA,
        hit_at_1: ratio(positive.filter((trial) => trial.hit1 === true).length, nP),
        hit_at_3: ratio(positive.filter((trial) => trial.hit3 === true).length, nP),
        false_accept: ratio(absent.filter((trial) => trial.status === 'ok').length, nA),
        positive_reject: ratio(
          positive.filter((trial) => trial.status === 'weak' || trial.status === 'empty').length,
          nP,
        ),
        median_error_ms: median(errors),
        missing: positive.filter((trial) => trial.top_anchor_ms === null).length,
        median_ms: median(latencies),
        p95_ms: p95(latencies),
      })
    }
  }

  const created = new Date(bootAt - 9 * 60 * 1000)
  const stamp = `${created.getFullYear()}${pad2(created.getMonth() + 1)}${pad2(created.getDate())}-${pad2(created.getHours())}${pad2(created.getMinutes())}`
  return {
    state: 'ready',
    run_id: `mock-run-${stamp}`,
    created_at: created.toISOString(),
    split: 'test',
    thresholds: { ...MOCK_THRESHOLDS },
    config: {
      models: {
        asr: 'faster-whisper / Whisper small',
        ocr: 'RapidOCR / PP-OCRv4',
        embed: 'BAAI/bge-small-zh-v1.5',
      },
      window_ms: 12000,
      step_ms: 6000,
      fusion_weights: { strong: 0.8, weak: 0.2 },
      dedupe_ms: 8000,
      top_k: 3,
      dataset: 'samples/local/demo.mp4',
    },
    calibration: {
      dev_questions: 8,
      dev_positive: 6,
      dev_absent: 2,
      method: '正例命中与负例拒答均衡最优，同分取高阈值',
      thresholds: { ...MOCK_THRESHOLDS },
    },
    notes: [
      'MOCK 数据：由 dev-mock-server.mjs 合成，仅用于前端联调与截图，不代表真实评测结果。',
      '阈值在 dev 校准后冻结，test 只用于报告；四模式共用同一批视频、窗口与去重规则。',
    ],
    metrics,
    trials,
  }
}

/* ========================================================================== */
/* 内存状态：视频 / 任务 / 重试 / 上传                                           */
/* ========================================================================== */

const videos = new Map()
const jobs = new Map()
const jobSims = new Map()
let idSeq = 0

function channelsForKey(key) {
  return key === 'blind_test' ? ['ocr'] : ['asr', 'ocr']
}

function addReadyVideo({ id, name, contentKey, rev = 'r1', createdAgo, elapsed, warnings = [] }) {
  const pack = packs[contentKey]
  const job = {
    id: `job-${id}-ready`,
    video_id: id,
    rev,
    state: 'ready',
    stage: null,
    elapsed_ms: elapsed,
    error_code: null,
    warnings: [...warnings],
    retryable: false,
    updated_at: isoAgo(createdAgo - 90000),
  }
  jobs.set(job.id, job)
  videos.set(id, {
    id,
    name,
    contentKey,
    duration_ms: pack?.duration ?? 90000,
    active_rev: rev,
    channels: channelsForKey(contentKey),
    media_url: `/api/videos/${id}/media`,
    latest_job: job,
    created_at: isoAgo(createdAgo),
    retryCount: 0,
  })
}

addReadyVideo({
  id: 'demo-90s',
  name: scripts?.videos?.demo?.title || '模型评估 · 90 秒演示样片',
  contentKey: 'demo',
  createdAgo: 14 * 60 * 1000,
  elapsed: 48210,
})

addReadyVideo({
  id: 'lecture-main',
  name: scripts?.videos?.lecture_main?.title || '模型评估、过拟合与正则化',
  contentKey: 'lecture_main',
  createdAgo: 6 * 60 * 60 * 1000,
  elapsed: 214300,
})

addReadyVideo({
  id: 'blind-ocr',
  name: `${scripts?.videos?.blind_test?.title || '从词袋到 Transformer：文本表示与注意力机制'}（仅画面）`,
  contentKey: 'blind_test',
  createdAgo: 26 * 60 * 60 * 1000,
  elapsed: 176420,
  warnings: ['未检测到讲解音轨，本视频仅建立画面文字索引。'],
})

// 解析中：不伪造百分比；阶段 / 已用时间随真实时钟推进（最终停在 index，不会自动 ready）。
{
  const id = 'math-processing'
  const job = {
    id: 'job-math-processing',
    video_id: id,
    rev: 'r1',
    state: 'processing',
    stage: 'ocr',
    elapsed_ms: 34000,
    error_code: null,
    warnings: [],
    retryable: false,
    updated_at: nowIso(),
  }
  jobs.set(job.id, job)
  jobSims.set(job.id, {
    kind: 'indefinite',
    startedAt: bootAt - 34000,
    baseElapsed: 34000,
    rev: 'r1',
  })
  videos.set(id, {
    id,
    name: '线性代数 · 第 3 讲：特征值与特征向量（解析中）',
    contentKey: 'demo',
    duration_ms: 0,
    active_rev: null,
    channels: [],
    media_url: `/api/videos/${id}/media`,
    latest_job: job,
    created_at: isoAgo(2 * 60 * 1000),
    retryCount: 0,
  })
}

// 解析失败：支持「重试解析」→ 排队 → 各阶段 → 就绪 的完整 mock 流程。
{
  const id = 'failed-sample'
  const job = {
    id: 'job-failed-sample',
    video_id: id,
    rev: 'r1',
    state: 'failed',
    stage: 'asr',
    elapsed_ms: 18450,
    error_code: 'ASR_FAILED',
    error_message: '语音转写失败：ASR 进程异常退出（exit code 1）。请检查模型文件后重试。',
    warnings: ['已跳过时长 00:02 的损坏音频分片。'],
    retryable: true,
    updated_at: isoAgo(24 * 60 * 1000),
  }
  jobs.set(job.id, job)
  videos.set(id, {
    id,
    name: '课堂录屏 · 第 2 组汇报（解析失败示例）',
    contentKey: 'demo',
    duration_ms: 0,
    active_rev: null,
    channels: [],
    media_url: `/api/videos/${id}/media`,
    latest_job: job,
    created_at: isoAgo(25 * 60 * 1000),
    retryCount: 0,
  })
}

function materializeJob(jobId) {
  const job = jobs.get(jobId)
  if (!job) return null
  const sim = jobSims.get(jobId)
  if (!sim) return job
  const now = Date.now()
  const elapsed = Math.max(0, (sim.baseElapsed ?? 0) + (now - sim.startedAt))
  if (sim.kind === 'indefinite') {
    job.state = 'processing'
    job.stage = elapsed < 240000 ? 'ocr' : 'index'
    job.elapsed_ms = elapsed
    job.updated_at = new Date(now).toISOString()
    return job
  }
  const readyAfter = sim.readyAfter
  job.elapsed_ms = elapsed
  job.updated_at = new Date(now).toISOString()
  if (elapsed >= readyAfter) {
    job.state = 'ready'
    job.stage = null
    job.error_code = null
    job.error_message = null
    job.warnings = []
    job.retryable = false
    job.rev = sim.rev
  } else if (elapsed < 700) {
    job.state = 'queued'
    job.stage = null
  } else {
    job.state = 'processing'
    const ratio = elapsed / readyAfter
    job.stage = ratio < 0.35 ? 'probe' : ratio < 0.58 ? 'asr' : ratio < 0.8 ? 'ocr' : 'index'
  }
  return job
}

function syncVideo(video) {
  if (!video) return null
  const job = materializeJob(video.latest_job?.id)
  if (!job) return video
  video.latest_job = job
  if (job.state === 'ready') {
    const sim = jobSims.get(job.id)
    const pack = packFor(video)
    const rev = sim?.rev || job.rev || 'r1'
    video.active_rev = rev
    video.channels = channelsForKey(video.contentKey)
    if (pack) video.duration_ms = pack.duration
  }
  return video
}

function publicJob(job) {
  const out = {
    id: job.id,
    video_id: job.video_id,
    rev: job.rev,
    state: job.state,
    stage: job.stage,
    elapsed_ms: Math.round(job.elapsed_ms),
    error_code: job.error_code ?? null,
    warnings: Array.isArray(job.warnings) ? job.warnings : [],
    retryable: Boolean(job.retryable),
    updated_at: job.updated_at,
  }
  if (job.error_message) out.error_message = job.error_message
  return out
}

function publicVideo(video) {
  syncVideo(video)
  return {
    id: video.id,
    name: video.name,
    duration_ms: video.duration_ms,
    active_rev: video.active_rev,
    channels: [...video.channels],
    media_url: video.media_url,
    latest_job: publicJob(video.latest_job),
    created_at: video.created_at,
  }
}

function listVideos() {
  return [...videos.values()]
    .sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)))
    .map(publicVideo)
}

function findMediaFile(video) {
  const preferred = path.join(SAMPLES_DIR, `${video.contentKey}.mp4`)
  const candidates = [
    preferred,
    path.join(SAMPLES_DIR, 'demo.mp4'),
    path.join(SAMPLES_DIR, 'new_demo.mp4'),
    path.join(SAMPLES_DIR, 'lecture_main.mp4'),
    path.join(SAMPLES_DIR, 'blind_test.mp4'),
  ]
  for (const candidate of candidates) {
    try {
      if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) return candidate
    } catch {
      /* ignore */
    }
  }
  return null
}

function findSlideFile(video, frame) {
  if (!frame || !frame.slideIndex) return null
  const candidate = path.join(
    SLIDES_DIR,
    video.contentKey,
    `slide_${pad2(frame.slideIndex)}.png`,
  )
  try {
    if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) return candidate
  } catch {
    /* ignore */
  }
  return null
}

function xmlEscape(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

/** 样片 PNG 缺失时的 SVG 关键帧后备（仅在 mock 中使用）。 */
function renderFallbackFrameSvg(video, frame) {
  const lines = String(frame.ocr_text || video.name).split('\n').filter(Boolean)
  const title = lines[0] || video.name
  const bullets = lines.slice(1, 5)
  const palettes = [
    ['#4f46e5', '#eef0ff'],
    ['#0f766e', '#e9f7f5'],
    ['#b45309', '#fff7e8'],
    ['#7c3aed', '#f3e8ff'],
  ]
  const [accent, soft] = palettes[frame.slideIndex % palettes.length]
  const bulletSvg = bullets
    .map(
      (line, index) =>
        `<circle cx="148" cy="${332 + index * 74}" r="7" fill="${accent}"/><text x="176" y="${342 + index * 74}" font-size="34" fill="#1f2937" font-family="Microsoft YaHei, PingFang SC, sans-serif">${xmlEscape(line.slice(0, 34))}</text>`,
    )
    .join('')
  return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="#fbfaf6"/>
  <rect x="0" y="0" width="18" height="720" fill="${accent}"/>
  <rect x="92" y="92" width="196" height="48" rx="24" fill="${soft}"/>
  <text x="190" y="124" text-anchor="middle" font-size="24" fill="${accent}" font-family="Microsoft YaHei, sans-serif">MOCK 关键帧</text>
  <text x="92" y="224" font-size="58" font-weight="700" fill="#111827" font-family="Microsoft YaHei, PingFang SC, sans-serif">${xmlEscape(title.slice(0, 26))}</text>
  <rect x="92" y="256" width="112" height="7" rx="3.5" fill="${accent}"/>
  ${bulletSvg}
  <text x="1188" y="666" text-anchor="end" font-size="24" fill="#9ca3af" font-family="Microsoft YaHei, sans-serif">${xmlEscape(video.name)} · ${xmlEscape(frame.frame_id)}</text>
</svg>`
}

/* ========================================================================== */
/* HTTP 工具                                                                    */
/* ========================================================================== */

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
  '.mp4': 'video/mp4',
  '.map': 'application/json; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
}

function sendJson(res, status, payload) {
  if (res.writableEnded || res.destroyed) return
  const body = JSON.stringify(payload)
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
    'Cache-Control': 'no-store',
    'X-TimeSeek-Mock': '1',
  })
  res.end(body)
}

function sendError(res, status, code, message, retryable = false) {
  sendJson(res, status, { code, message, retryable })
}

async function readJsonBody(req, limit = 1024 * 1024) {
  return new Promise((resolve, reject) => {
    const chunks = []
    let size = 0
    req.on('data', (chunk) => {
      size += chunk.length
      if (size > limit) {
        reject(Object.assign(new Error('body too large'), { status: 413 }))
        req.destroy()
        return
      }
      chunks.push(chunk)
    })
    req.on('end', () => {
      try {
        const text = Buffer.concat(chunks).toString('utf8')
        resolve(text ? JSON.parse(text) : {})
      } catch {
        reject(Object.assign(new Error('invalid json'), { status: 400 }))
      }
    })
    req.on('error', reject)
  })
}

function parseMultipartFilename(headerBuffer) {
  const headerText = headerBuffer.toString('latin1')
  const match = /filename="([^"]*)"/i.exec(headerText)
  if (!match) return ''
  let filename = ''
  try {
    filename = Buffer.from(match[1], 'latin1').toString('utf8')
  } catch {
    filename = match[1]
  }
  filename = filename.replace(/\\/g, '/').split('/').pop() || ''
  return filename.replace(/[\u0000-\u001f\u007f]/g, '').trim()
}

/** 接收上传：不在 mock 里保存真实文件内容（磁盘上无残留），只解析 multipart 文件名与大小。 */
function receiveUpload(req) {
  return new Promise((resolve, reject) => {
    const declared = Number(req.headers['content-length'] || 0)
    if (declared > MAX_UPLOAD_BYTES) {
      req.resume()
      reject(Object.assign(new Error('too large'), { status: 413 }))
      return
    }
    const captured = []
    let capturedBytes = 0
    let total = 0
    req.on('data', (chunk) => {
      total += chunk.length
      if (capturedBytes < 256 * 1024) {
        const slice = chunk.subarray(0, Math.min(chunk.length, 256 * 1024 - capturedBytes))
        captured.push(slice)
        capturedBytes += slice.length
      }
    })
    req.on('end', () => {
      if (total > MAX_UPLOAD_BYTES) {
        reject(Object.assign(new Error('too large'), { status: 413 }))
        return
      }
      resolve({ total, filename: parseMultipartFilename(Buffer.concat(captured)) })
    })
    req.on('error', reject)
  })
}

function parseRange(rangeHeader, size) {
  if (!rangeHeader) return null
  const match = /^bytes=(\d*)-(\d*)$/.exec(String(rangeHeader).trim())
  if (!match) return 'invalid'
  const [, rawStart, rawEnd] = match
  if (rawStart === '' && rawEnd === '') return 'invalid'
  let start
  let end
  if (rawStart === '') {
    const suffix = Number(rawEnd)
    if (!Number.isFinite(suffix) || suffix <= 0) return 'invalid'
    start = Math.max(0, size - suffix)
    end = size - 1
  } else {
    start = Number(rawStart)
    end = rawEnd === '' ? size - 1 : Number(rawEnd)
    if (!Number.isFinite(start) || !Number.isFinite(end)) return 'invalid'
    end = Math.min(end, size - 1)
  }
  if (start < 0 || start >= size || end < start) return 'invalid'
  return { start, end }
}

/* ========================================================================== */
/* 媒体 / 关键帧 / 静态资源                                                      */
/* ========================================================================== */

function serveMedia(req, res, video) {
  const file = findMediaFile(video)
  if (!file) {
    sendError(
      res,
      404,
      'MEDIA_UNAVAILABLE',
      'Mock 未找到样片 MP4（samples/local）。请先运行样片生成脚本，或直接使用真实后端。',
      true,
    )
    return
  }
  const stat = fs.statSync(file)
  const size = stat.size
  const range = parseRange(req.headers.range, size)
  if (range === 'invalid') {
    res.writeHead(416, {
      'Content-Range': `bytes */${size}`,
      'Content-Type': 'application/json; charset=utf-8',
      'Accept-Ranges': 'bytes',
    })
    res.end(JSON.stringify({ code: 'RANGE_NOT_SATISFIABLE', message: '请求的字节范围无效。', retryable: false }))
    return
  }
  const baseHeaders = {
    'Content-Type': 'video/mp4',
    'Accept-Ranges': 'bytes',
    'Cache-Control': 'no-store',
    'X-TimeSeek-Mock': '1',
  }
  if (range) {
    const { start, end } = range
    res.writeHead(206, {
      ...baseHeaders,
      'Content-Range': `bytes ${start}-${end}/${size}`,
      'Content-Length': end - start + 1,
    })
    if (req.method === 'HEAD') {
      res.end()
      return
    }
    const stream = fs.createReadStream(file, { start, end })
    stream.on('error', () => res.destroy())
    stream.pipe(res)
  } else {
    res.writeHead(200, { ...baseHeaders, 'Content-Length': size })
    if (req.method === 'HEAD') {
      res.end()
      return
    }
    const stream = fs.createReadStream(file)
    stream.on('error', () => res.destroy())
    stream.pipe(res)
  }
}

function serveFrame(req, res, video, frameId, rev) {
  syncVideo(video)
  if (!video.active_rev || video.latest_job?.state !== 'ready') {
    sendError(res, 409, 'NOT_READY', '视频仍在解析中，关键帧暂不可用。', true)
    return
  }
  if (!rev) {
    sendError(res, 422, 'VALIDATION_ERROR', '缺少必填查询参数 rev。', false)
    return
  }
  if (rev !== video.active_rev) {
    sendError(res, 409, 'REV_UNAVAILABLE', '请求的关键帧版本不可用，请刷新后重试。', true)
    return
  }
  const pack = packFor(video)
  const frame = pack?.frames.find((item) => item.frame_id === frameId)
  if (!frame) {
    sendError(res, 404, 'FRAME_NOT_FOUND', '关键帧不存在。', false)
    return
  }
  const slideFile = findSlideFile(video, frame)
  if (slideFile) {
    const stat = fs.statSync(slideFile)
    res.writeHead(200, {
      'Content-Type': 'image/png',
      'Content-Length': stat.size,
      'Cache-Control': 'no-store',
      'X-TimeSeek-Mock': '1',
    })
    if (req.method === 'HEAD') {
      res.end()
      return
    }
    const stream = fs.createReadStream(slideFile)
    stream.on('error', () => res.destroy())
    stream.pipe(res)
    return
  }
  const svg = renderFallbackFrameSvg(video, frame)
  res.writeHead(200, {
    'Content-Type': 'image/svg+xml; charset=utf-8',
    'Content-Length': Buffer.byteLength(svg),
    'Cache-Control': 'no-store',
    'X-TimeSeek-Mock': '1',
  })
  res.end(req.method === 'HEAD' ? undefined : svg)
}

const MOCK_RIBBON = `
<style>
  #ts-mock-ribbon{display:flex;align-items:center;justify-content:center;gap:6px;min-height:30px;padding:4px 12px;
    background:#111827;color:#fde68a;font:600 12px/1.4 "Segoe UI","Microsoft YaHei",sans-serif;
    letter-spacing:.02em;user-select:none;text-align:center}
  #ts-mock-ribbon::before{content:"";width:7px;height:7px;border-radius:50%;background:#fbbf24}
</style>
<div id="ts-mock-ribbon" role="note" aria-label="Mock 演示数据，非真实评测">MOCK 演示数据 · 非真实评测 · 由 dev-mock-server 提供</div>
`

function injectRibbon(html) {
  if (html.includes('id="ts-mock-ribbon"')) return html
  if (html.includes('<div id="app">')) return html.replace('<div id="app">', `${MOCK_RIBBON}\n<div id="app">`)
  if (html.includes('<body')) return html.replace(/(<body[^>]*>)/i, `$1${MOCK_RIBBON}`)
  return MOCK_RIBBON + html
}

function serveHtmlFile(res, filePath) {
  try {
    const html = injectRibbon(fs.readFileSync(filePath, 'utf8'))
    res.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8',
      'Content-Length': Buffer.byteLength(html),
      'Cache-Control': 'no-store',
      'X-TimeSeek-Mock': '1',
    })
    res.end(html)
  } catch {
    res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('mock: 无法读取 web/dist/index.html，请先在 web/ 运行 npm run build。')
  }
}

function serveStatic(req, res, pathname) {
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    res.writeHead(405, { Allow: 'GET, HEAD', 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('Method Not Allowed')
    return
  }
  let relative
  try {
    relative = decodeURIComponent(pathname).replace(/^\/+/, '')
  } catch {
    res.writeHead(400, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('Bad Request')
    return
  }
  if (relative === '') relative = 'index.html'
  const resolved = path.resolve(DIST_DIR, relative)
  if (resolved !== DIST_DIR && !resolved.startsWith(DIST_DIR + path.sep)) {
    res.writeHead(403, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('Forbidden')
    return
  }
  if (fs.existsSync(resolved) && fs.statSync(resolved).isFile()) {
    if (resolved.endsWith('.html')) {
      serveHtmlFile(res, resolved)
      return
    }
    const ext = path.extname(resolved).toLowerCase()
    const stat = fs.statSync(resolved)
    res.writeHead(200, {
      'Content-Type': MIME[ext] || 'application/octet-stream',
      'Content-Length': stat.size,
      'Cache-Control': ext === '.html' ? 'no-store' : 'public, max-age=3600',
      'X-TimeSeek-Mock': '1',
    })
    if (req.method === 'HEAD') {
      res.end()
      return
    }
    const stream = fs.createReadStream(resolved)
    stream.on('error', () => res.destroy())
    stream.pipe(res)
    return
  }
  // 有扩展名的缺失资源按 404 处理；其余路径（/watch/:id、/experiments 等）回退到 SPA index.html。
  if (path.extname(relative) && relative !== 'index.html') {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('Not Found')
    return
  }
  serveHtmlFile(res, path.join(DIST_DIR, 'index.html'))
}

/* ========================================================================== */
/* API 路由                                                                     */
/* ========================================================================== */

let experimentCache = null

async function handleApi(req, res, url) {
  const method = req.method || 'GET'
  const pathname = url.pathname
  const segments = pathname
    .split('/')
    .filter(Boolean)
    .map((segment) => {
      try {
        return decodeURIComponent(segment)
      } catch {
        return segment
      }
    })

  // GET /api/health
  if (method === 'GET' && pathname === '/api/health') {
    sendJson(res, 200, {
      version: '1.0.0-mock',
      offline: true,
      asr_ready: true,
      ocr_ready: true,
      embed_ready: true,
      asr_device: 'cpu (mock)',
      embed_device: 'cpu (mock)',
    })
    return
  }

  // /api/videos
  if (pathname === '/api/videos') {
    if (method === 'GET') {
      sendJson(res, 200, { items: listVideos() })
      return
    }
    if (method === 'POST') {
      try {
        const { total, filename } = await receiveUpload(req)
        await sleep(320)
        if (!filename) {
          sendError(res, 422, 'FILE_REQUIRED', '缺少 multipart 字段 file（MP4 文件）。', false)
          return
        }
        if (!/\.mp4$/i.test(filename)) {
          sendError(res, 415, 'UNSUPPORTED_FORMAT', `仅支持 .mp4 视频，收到「${filename}」。`, false)
          return
        }
        const baseName = filename.replace(/\.[^.]+$/, '') || '新导入的视频'
        const cacheHit = /(new_demo|demo|样片|cache|缓存|复用)/i.test(baseName)
        const videoId = `video-${crypto.randomUUID().slice(0, 8)}`
        const jobId = `job-${crypto.randomUUID().slice(0, 8)}`
        const job = {
          id: jobId,
          video_id: videoId,
          rev: 'r1',
          state: 'queued',
          stage: null,
          elapsed_ms: 0,
          error_code: null,
          warnings: [],
          retryable: false,
          updated_at: nowIso(),
        }
        jobs.set(jobId, job)
        jobSims.set(jobId, {
          kind: 'ready',
          startedAt: Date.now(),
          baseElapsed: 0,
          readyAfter: cacheHit ? 2600 : 8000,
          rev: 'r1',
        })
        videos.set(videoId, {
          id: videoId,
          name: baseName,
          contentKey: 'new_demo',
          duration_ms: 0,
          active_rev: null,
          channels: [],
          media_url: `/api/videos/${videoId}/media`,
          latest_job: job,
          created_at: nowIso(),
          retryCount: 0,
        })
        sendJson(res, cacheHit ? 200 : 202, {
          video_id: videoId,
          job_id: jobId,
          cache_hit: cacheHit,
        })
        console.log(
          `[mock] upload ${filename} (${(total / 1024 / 1024).toFixed(1)} MB) -> ${videoId} cache_hit=${cacheHit}`,
        )
      } catch (err) {
        if (err?.status === 413) {
          sendError(res, 413, 'PAYLOAD_TOO_LARGE', '文件过大：mock 上限为 500 MB。', false)
        } else {
          sendError(res, 400, 'BAD_REQUEST', '无法解析上传请求。', true)
        }
      }
      return
    }
  }

  // /api/jobs/:id
  if (segments[1] === 'jobs' && segments.length === 3 && method === 'GET') {
    const job = materializeJob(segments[2])
    if (!job) {
      sendError(res, 404, 'JOB_NOT_FOUND', '解析任务不存在。', false)
      return
    }
    const video = videos.get(job.video_id)
    if (video) syncVideo(video)
    sendJson(res, 200, publicJob(job))
    return
  }

  // /api/videos/:id ...
  if (segments[1] === 'videos' && segments.length >= 3) {
    const videoId = segments[2]
    const video = videos.get(videoId)
    if (!video) {
      sendError(res, 404, 'VIDEO_NOT_FOUND', '视频不存在或已被移除。', false)
      return
    }
    syncVideo(video)

    if (segments.length === 3 && method === 'GET') {
      sendJson(res, 200, publicVideo(video))
      return
    }

    if (segments.length === 4 && segments[3] === 'retry' && method === 'POST') {
      const latest = video.latest_job
      if (latest.state === 'queued' || latest.state === 'processing') {
        sendError(res, 409, 'ALREADY_PROCESSING', '该视频正在解析中，请稍候。', true)
        return
      }
      if (latest.state === 'ready') {
        sendError(res, 409, 'ALREADY_READY', '该视频已经就绪，无需重试。', false)
        return
      }
      if (latest.retryable === false) {
        sendError(res, 409, 'NOT_RETRYABLE', '该错误被标记为不可重试。', false)
        return
      }
      const jobId = `job-${crypto.randomUUID().slice(0, 8)}`
      const rev = `r${(video.retryCount ?? 0) + 1}`
      const job = {
        id: jobId,
        video_id: video.id,
        rev,
        state: 'queued',
        stage: null,
        elapsed_ms: 0,
        error_code: null,
        warnings: [],
        retryable: false,
        updated_at: nowIso(),
      }
      jobs.set(jobId, job)
      jobSims.set(jobId, {
        kind: 'ready',
        startedAt: Date.now(),
        baseElapsed: 0,
        readyAfter: 6500,
        rev,
      })
      video.latest_job = job
      video.retryCount = (video.retryCount ?? 0) + 1
      sendJson(res, 202, { video_id: video.id, job_id: jobId, cache_hit: false })
      return
    }

    if (segments.length === 4 && segments[3] === 'timeline' && method === 'GET') {
      if (!video.active_rev || video.latest_job.state !== 'ready') {
        sendError(res, 409, 'NOT_READY', '视频仍在解析中，时间轴暂不可用。', true)
        return
      }
      const revParam = url.searchParams.get('rev')
      if (revParam && revParam !== video.active_rev) {
        sendError(res, 409, 'REV_UNAVAILABLE', '请求的索引版本不可用，请刷新后重试。', true)
        return
      }
      sendJson(res, 200, publicTimeline(video, video.active_rev))
      return
    }

    if (segments.length === 4 && segments[3] === 'media' && (method === 'GET' || method === 'HEAD')) {
      serveMedia(req, res, video)
      return
    }

    if (segments.length === 5 && segments[3] === 'frames' && (method === 'GET' || method === 'HEAD')) {
      serveFrame(req, res, video, segments[4], url.searchParams.get('rev') || '')
      return
    }

    if (segments.length === 4 && segments[3] === 'search' && method === 'POST') {
      if (!video.active_rev || video.latest_job.state !== 'ready') {
        sendError(res, 409, 'NOT_READY', '视频仍在解析或索引尚未就绪，请稍后重试。', true)
        return
      }
      let body
      try {
        body = await readJsonBody(req)
      } catch {
        sendError(res, 400, 'BAD_REQUEST', '请求体不是合法的 JSON。', true)
        return
      }
      if (typeof body !== 'object' || body === null) {
        sendError(res, 422, 'VALIDATION_ERROR', '请求体应为 JSON 对象。', false)
        return
      }
      const rawQuery = typeof body.query === 'string' ? body.query.trim() : ''
      if (!rawQuery || Array.from(rawQuery).length > 200) {
        sendError(res, 422, 'VALIDATION_ERROR', 'query 不能为空，且长度不能超过 200 个字符。', false)
        return
      }
      const mode = body.mode === undefined ? 'fusion' : body.mode
      if (!MODES.includes(mode)) {
        sendError(res, 422, 'INVALID_MODE', 'mode 必须是 keyword / asr / ocr / fusion 之一。', false)
        return
      }
      const topK = body.top_k === undefined ? 3 : body.top_k
      if (!Number.isInteger(topK) || topK < 1 || topK > 10) {
        sendError(res, 422, 'INVALID_TOP_K', 'top_k 必须是 1–10 的整数。', false)
        return
      }
      if (body.rev !== undefined && body.rev !== null && String(body.rev) !== video.active_rev) {
        sendError(res, 409, 'REV_UNAVAILABLE', '请求的索引版本不可用，请刷新后重试。', true)
        return
      }
      const channels = video.channels
      if (mode === 'asr' && !channels.includes('asr')) {
        sendError(res, 409, 'CHANNEL_UNAVAILABLE', '当前视频没有可用的语音通道（asr），无法使用仅语音模式。', false)
        return
      }
      if (mode === 'ocr' && !channels.includes('ocr')) {
        sendError(res, 409, 'CHANNEL_UNAVAILABLE', '当前视频没有可用的画面通道（ocr），无法使用仅画面模式。', false)
        return
      }
      if (mode === 'fusion' && !channels.includes('asr') && !channels.includes('ocr')) {
        sendError(res, 409, 'CHANNEL_UNAVAILABLE', '当前视频没有可用的语音或画面通道。', false)
        return
      }
      const timeline = publicTimeline(video, video.active_rev)
      // 含「慢」的查询故意延迟，便于验证「快速重复检索时旧响应不能覆盖新结果」。
      const delayMs = /慢|slow/i.test(rawQuery) ? 900 : 90
      await sleep(delayMs)
      if (res.writableEnded || res.destroyed) return
      const result = makeSearchResult(video, timeline, rawQuery, mode, topK)
      sendJson(res, 200, result)
      return
    }
  }

  // /api/experiments/latest
  if (pathname === '/api/experiments/latest' && method === 'GET') {
    if (EXPERIMENTS_MODE === 'empty' || url.searchParams.get('state') === 'empty') {
      sendJson(res, 200, { state: 'empty', run_id: null, created_at: null, metrics: [], trials: [] })
      return
    }
    if (!experimentCache) experimentCache = buildExperiment()
    sendJson(res, 200, experimentCache)
    return
  }

  sendError(res, 404, 'NOT_FOUND', `接口不存在：${method} ${pathname}`, false)
}

/* ========================================================================== */
/* 服务器                                                                       */
/* ========================================================================== */

const server = http.createServer(async (req, res) => {
  const started = Date.now()
  let url
  try {
    url = new URL(req.url || '/', `http://${HOST}:${PORT}`)
  } catch {
    res.writeHead(400, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('Bad Request')
    return
  }
  res.on('finish', () => {
    if (url.pathname.startsWith('/api/')) {
      const ms = Date.now() - started
      console.log(`[mock] ${req.method} ${url.pathname} -> ${res.statusCode} (${ms}ms)`)
    }
  })
  try {
    if (url.pathname === '/api' || url.pathname.startsWith('/api/')) {
      await handleApi(req, res, url)
    } else {
      serveStatic(req, res, url.pathname)
    }
  } catch (err) {
    console.error('[mock] unhandled error:', err)
    if (!res.headersSent) sendError(res, 500, 'MOCK_ERROR', 'mock 服务内部错误。', true)
    else res.destroy()
  }
})

server.on('error', (err) => {
  if (err.code === 'EADDRINUSE') {
    console.error(
      `[mock] 端口 ${PORT} 已被占用。可能是真实后端正在运行（那就不需要 mock），或另一个 mock 实例未关闭；请先确认后再启动。`,
    )
  } else {
    console.error('[mock] server error:', err)
  }
  process.exit(1)
})

server.listen(PORT, HOST, () => {
  console.log(`\nTimeSeek dev mock 已启动：http://${HOST}:${PORT}/`)
  console.log(`  静态目录：${DIST_DIR}${fs.existsSync(path.join(DIST_DIR, 'index.html')) ? '' : '（尚未构建，请先 npm run build）'}`)
  console.log('  API：/api/health /api/videos /api/jobs/:id /api/videos/:id/{timeline,media,frames/:f,search,retry} /api/experiments/latest')
  console.log(`  实验页模式：${EXPERIMENTS_MODE}${EXPERIMENTS_MODE === 'ready' ? '（合成 mock 指标与 trials，仅用于前端联调）' : '（尚未运行实验）'}`)
  console.log('  内容包：' + Object.keys(packs).map((key) => `${key}(${packs[key].duration}ms, ${packs[key].utterances.length} 字幕 / ${packs[key].frames.length} 帧)`).join(' · '))
  const sampleFile = findMediaFile({ contentKey: 'demo' })
  console.log(`  媒体：${sampleFile ? path.relative(PROJECT_ROOT, sampleFile) : '未找到 samples/local/demo.mp4，视频封面/播放将退化为占位'}`)
  console.log('  页面左下角会显示「MOCK 演示数据」角标；关闭本进程（Ctrl+C）后再启动真实后端。\n')
})

for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => {
    console.log('\n[mock] 正在关闭…')
    server.close(() => process.exit(0))
    setTimeout(() => process.exit(0), 1200).unref()
  })
}
