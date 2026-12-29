#!/usr/bin/env node
/**
 * TimeSeek 前端交互走查（仅开发用，不参与打包）。
 * 通过本机 Edge headless + CDP 做真实浏览器交互断言：证据跳转 / seek 校验 / 播放 /
 * 展开关键帧 / Enter 检索 / 输入法 composing 防误触 / 单通道禁用 / 过期响应 / 实验筛选展开 /
 * 重试轮询 / 上传流程。结果写入 screenshots/e2e-report-<tag>.json。
 *
 * 用法（web/ 目录）：
 *   node scripts/ui-e2e.mjs --suite real --base http://127.0.0.1:8000 --video <video_id>
 *   node scripts/ui-e2e.mjs --suite mock --base http://127.0.0.1:8010
 *   node scripts/ui-e2e.mjs --suite practice --base http://127.0.0.1:8000  （本地模拟出题，不调用付费接口）
 *
 * 注意：mock 套件会触发 mock 的 retry / upload（只改 mock 内存状态）；请不要对真实后端运行 mock 套件。
 */
import { spawn, spawnSync } from 'node:child_process'
import fs from 'node:fs'
import net from 'node:net'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const WEB_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const OUT_DIR = path.join(WEB_DIR, 'screenshots')
if (!fs.existsSync(OUT_DIR)) fs.mkdirSync(OUT_DIR, { recursive: true })

function parseArgs(argv) {
  const out = {}
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i]
    if (!arg.startsWith('--')) continue
    const key = arg.slice(2)
    const value = argv[i + 1]
    if (value !== undefined && !value.startsWith('--')) {
      out[key] = value
      i += 1
    } else {
      out[key] = true
    }
  }
  return out
}

const args = parseArgs(process.argv.slice(2))
const SUITE = ['mock', 'practice'].includes(args.suite) ? args.suite : 'real'
const BASE = String(args.base || (SUITE === 'mock' ? 'http://127.0.0.1:8010' : 'http://127.0.0.1:8000')).replace(/\/+$/, '')
const TAG = String(args.tag || SUITE)
const EDGE_PATH = process.env.EDGE_PATH || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const WIDTH = 1366
const HEIGHT = 768
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

async function getFreePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer()
    srv.unref()
    srv.on('error', reject)
    srv.listen(0, '127.0.0.1', () => {
      const address = srv.address()
      const port = typeof address === 'object' && address ? address.port : 0
      srv.close(() => resolve(port))
    })
  })
}

const DEBUG_PORT = await getFreePort()

const checks = []
let failed = 0
function check(name, condition, detail = '') {
  const ok = Boolean(condition)
  if (!ok) failed += 1
  checks.push({ name, ok, detail: String(detail) })
  console.log(`  ${ok ? '✓' : '✗'} ${name}${detail ? ` — ${detail}` : ''}`)
  return ok
}

const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), 'ts-edge-e2e-'))
const edge = spawn(
  EDGE_PATH,
  [
    '--headless=new',
    '--disable-gpu',
    '--hide-scrollbars',
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-extensions',
    '--mute-audio',
    '--autoplay-policy=no-user-gesture-required',
    `--remote-debugging-port=${DEBUG_PORT}`,
    '--remote-allow-origins=*',
    `--user-data-dir=${profileDir}`,
    `--window-size=${WIDTH},${HEIGHT}`,
    'about:blank',
  ],
  { stdio: 'ignore' },
)

let ws = null
let seq = 0
const pending = new Map()
const pageErrors = []
const consoleErrors = []

function cleanup() {
  try {
    ws?.close()
  } catch {
    /* ignore */
  }
  try {
    if (edge.pid) spawnSync('taskkill', ['/PID', String(edge.pid), '/T', '/F'], { stdio: 'ignore' })
  } catch {
    /* ignore */
  }
  try {
    fs.rmSync(profileDir, { recursive: true, force: true })
  } catch {
    /* ignore */
  }
}

function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++seq
    pending.set(id, { resolve, reject })
    ws.send(JSON.stringify({ id, method, params }))
  })
}

async function connect() {
  let wsUrl = null
  for (let i = 0; i < 100; i += 1) {
    try {
      const response = await fetch(`http://127.0.0.1:${DEBUG_PORT}/json/list`)
      const targets = await response.json()
      const page = targets.find((target) => target.type === 'page')
      if (page?.webSocketDebuggerUrl) {
        wsUrl = page.webSocketDebuggerUrl
        break
      }
    } catch {
      /* retry */
    }
    await sleep(150)
  }
  if (!wsUrl) throw new Error('无法连接 Edge CDP')
  ws = new WebSocket(wsUrl)
  await new Promise((resolve, reject) => {
    ws.addEventListener('open', () => resolve(), { once: true })
    ws.addEventListener('error', () => reject(new Error('CDP 连接失败')), { once: true })
  })
  ws.addEventListener('message', (event) => {
    let message
    try {
      message = JSON.parse(String(event.data))
    } catch {
      return
    }
    if (message.id && pending.has(message.id)) {
      const entry = pending.get(message.id)
      pending.delete(message.id)
      if (message.error) entry.reject(new Error(message.error.message || 'CDP error'))
      else entry.resolve(message.result)
      return
    }
    if (message.method === 'Runtime.exceptionThrown') {
      pageErrors.push(message.params?.exceptionDetails?.exception?.description || message.params?.exceptionDetails?.text || '页面异常')
    }
    if (message.method === 'Runtime.consoleAPICalled' && message.params?.type === 'error') {
      consoleErrors.push((message.params.args || []).map((item) => item.value ?? item.description ?? '').join(' '))
    }
  })
  await send('Page.enable')
  await send('Runtime.enable')
  await send('DOM.enable')
  await setViewport(WIDTH, HEIGHT)
}

async function setViewport(width, height) {
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false })
  await sleep(260)
}

async function evaluate(expression) {
  const result = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
  if (result.exceptionDetails) {
    throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text || 'evaluate 失败')
  }
  return result.result?.value
}

async function waitFor(expression, label, timeoutMs = 20000) {
  const started = Date.now()
  while (Date.now() - started < timeoutMs) {
    try {
      if (await evaluate(`(() => { try { return Boolean(${expression}); } catch (error) { return false; } })()`)) return true
    } catch {
      /* retry */
    }
    await sleep(140)
  }
  throw new Error(`等待超时（${label}）`)
}

async function navigate(url) {
  pageErrors.length = 0
  consoleErrors.length = 0
  await send('Page.navigate', { url })
  await waitFor(`document.readyState === 'complete'`, '页面加载')
}

async function screenshot(name) {
  const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false })
  const target = path.join(OUT_DIR, name)
  fs.writeFileSync(target, Buffer.from(shot.data, 'base64'))
  console.log(`  · 截图 screenshots/${name}`)
}

async function api(pathname, init) {
  const response = await fetch(`${BASE}${pathname}`, init)
  let body = null
  try {
    body = await response.json()
  } catch {
    body = null
  }
  return { status: response.status, body }
}

function setInputValue(text) {
  return evaluate(`(() => {
    const input = document.querySelector('.query-input');
    if (!input) return false;
    input.focus();
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    setter.call(input, ${JSON.stringify(text)});
    input.dispatchEvent(new Event('input', { bubbles: true }));
    return true;
  })()`)
}

function dispatchEnter(composing = false) {
  return evaluate(`(() => {
    const input = document.querySelector('.query-input');
    if (!input) return false;
    input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true, isComposing: ${composing ? 'true' : 'false'} }));
    return true;
  })()`)
}

async function waitSearchDone(expectedQuery, timeoutMs = 25000) {
  await waitFor(
    `(() => { const q = document.querySelector('.results-query')?.textContent || ''; return q.includes(${JSON.stringify(expectedQuery)}) && !!document.querySelector('.evidence-card, .empty-result, .search-error'); })()`,
    `检索完成：${expectedQuery}`,
    timeoutMs,
  )
}

/* ========================================================================== */
/* real 套件：对真实后端做核心工作台交互                                         */
/* ========================================================================== */

async function realSuite() {
  const videos = await api('/api/videos')
  const ready = (videos.body?.items || []).find((item) => item.latest_job?.state === 'ready')
  const videoId = String(args.video || ready?.id || '')
  if (!videoId) throw new Error('真实后端没有 ready 视频，无法运行 real 套件')
  console.log(`\n=== real 套件：video=${videoId} name=${ready?.name || ''} ===`)

  const query1 = String(args.query || 'Early Stopping')
  const search1 = await api(`/api/videos/${encodeURIComponent(videoId)}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query: query1, mode: 'fusion', top_k: 3 }),
  })
  console.log(`API search「${query1}」→ status=${search1.body?.status} hits=${search1.body?.hits?.length} first=${JSON.stringify(search1.body?.hits?.[0]?.seek_ms)}ms`)
  check('真实后端 search 返回 200 且有 hits', search1.status === 200 && (search1.body?.hits?.length || 0) > 0, `status=${search1.body?.status} hits=${search1.body?.hits?.length}`)
  const expected = search1.body?.hits?.[0]

  await navigate(`${BASE}/watch/${encodeURIComponent(videoId)}?q=${encodeURIComponent(query1)}&mode=fusion`)
  await waitFor(`!!document.querySelector('.evidence-card, .empty-result, .search-error, .process-card')`, '自动检索完成', 30000)
  await sleep(1200)
  check('直接从 URL 打开 /watch/:id?q= 自动填入并检索', await evaluate(`document.querySelector('.query-input')?.value === ${JSON.stringify(query1)} && document.querySelectorAll('.evidence-card').length > 0`))
  const statusText = await evaluate(`document.querySelector('.result-status')?.textContent?.trim() || ''`)
  const statusMatches = await evaluate(`!!document.querySelector('.result-status.tone-${expected && search1.body?.status === 'ok' ? 'ok' : 'warn'}')`)
  check('状态标识与接口 status 一致', statusMatches, `DOM: ${statusText}；接口: ${search1.body?.status}`)

  /* 1366×768 首屏 + 64/36 两列 */
  const geometry = await evaluate(`(() => {
    const rect = (selector) => { const el = document.querySelector(selector); if (!el) return null; const r = el.getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), height: Math.round(r.height) }; };
    return { video: rect('.player-video'), input: rect('.query-input'), card: rect('.evidence-card'), left: rect('.left-col'), right: rect('.right-col') };
  })()`)
  check('1366×768 首屏可见播放器', geometry.video && geometry.video.top >= 0 && geometry.video.bottom <= 768, JSON.stringify(geometry.video))
  check('1366×768 首屏可见输入框', geometry.input && geometry.input.top >= 0 && geometry.input.bottom <= 768, JSON.stringify(geometry.input))
  check('1366×768 首屏可见首条命中', geometry.card && geometry.card.top >= 0 && geometry.card.top < 768, `card.top=${geometry.card?.top}`)
  const ratio = geometry.left && geometry.right ? geometry.left.width / (geometry.left.width + geometry.right.width) : 0
  check('宽屏两列约 64% / 36%', ratio > 0.6 && ratio < 0.68 && Math.abs(geometry.left.top - geometry.right.top) <= 4, `left=${geometry.left?.width}px right=${geometry.right?.width}px ratio=${ratio.toFixed(3)}`)

  /* <960px 纵排 */
  await setViewport(900, 900)
  const stacked = await evaluate(`(() => { const l = document.querySelector('.left-col')?.getBoundingClientRect(); const r = document.querySelector('.right-col')?.getBoundingClientRect(); return l && r ? { leftBottom: Math.round(l.bottom), rightTop: Math.round(r.top), rightLeft: Math.round(r.left), leftLeft: Math.round(l.left) } : null; })()`)
  check('<960px 改为纵排（右侧检索区位于播放器下方）', stacked && stacked.rightTop >= stacked.leftBottom - 2 && Math.abs(stacked.rightLeft - stacked.leftLeft) <= 3, JSON.stringify(stacked))
  await setViewport(WIDTH, HEIGHT)

  /* 展开详情 / 关键帧 */
  await evaluate(`document.querySelector('.evidence-card .ev-detail-toggle')?.click()`)
  await waitFor(`!!document.querySelector('.ev-detail')`, '证据详情展开')
  let frameLoaded = false
  if (expected?.frame_id) {
    try {
      await waitFor(`(() => { const img = document.querySelector('.ev-detail img'); return !!img && img.complete && img.naturalWidth > 0; })()`, '关键帧图片加载', 8000)
      frameLoaded = true
    } catch {
      frameLoaded = false
    }
  }
  const detail = await evaluate(`(() => {
    const d = document.querySelector('.ev-detail');
    const img = d?.querySelector('img');
    return { text: d?.textContent?.replace(/\\s+/g, ' ').trim() || '', img: img ? { naturalWidth: img.naturalWidth, naturalHeight: img.naturalHeight, src: img.getAttribute('src') } : null };
  })()`)
  check('证据详情含窗口 / 锚点 / 跳转起点 / 三路分数', ['窗口', '锚点', '跳转起点', '语音分数', '画面分数', '最终分数'].every((key) => detail.text.includes(key)))
  check('详情分数保留三位小数', /\d\.\d{3}/.test(detail.text), (detail.text.match(/\d\.\d{3}/g) || []).slice(0, 4).join(', '))
  if (expected?.frame_id) {
    check('关键帧通过 rev 参数加载成功（naturalWidth>0）', frameLoaded, detail.img ? `natural=${detail.img.naturalWidth}×${detail.img.naturalHeight} src=${detail.img.src}` : '无 img')
  } else {
    check('主证据为语音（无 frame_id）时详情优雅降级', detail.text.includes('没有关联关键帧') || detail.text.includes('画面文字'))
  }
  /* 点击「回到原片」 */
  await evaluate(`window.scrollTo(0, 0)`)
  await evaluate(`document.querySelector('.evidence-card .ev-jump')?.click()`)
  try {
    await waitFor(
      `(() => { const text = document.querySelector('.seek-feedback')?.textContent || ''; return (text.includes('已定位到') || text.includes('已跳到')) && (text.includes('已开始播放') || text.includes('浏览器阻止') || text.includes('已尝试')); })()`,
      'seeked + 播放尝试',
      10000,
    )
  } catch {
    /* 下方记录反馈，交由 check 判断 */
  }
  await sleep(650)
  const seek1 = await evaluate(`(() => {
    const v = document.querySelector('.player-video');
    const card = document.querySelector('.evidence-card.is-selected');
    const fb = document.querySelector('.seek-feedback');
    const style = card ? getComputedStyle(card) : null;
    return {
      currentMs: v ? Math.round(v.currentTime * 1000) : -1,
      paused: v ? v.paused : null,
      feedback: fb?.textContent?.replace(/\\s+/g, ' ').trim() || '',
      selectedCount: document.querySelectorAll('.evidence-card.is-selected').length,
      borderColor: style?.borderColor || '',
      boxShadow: style?.boxShadow || '',
      activeUtterance: document.querySelector('.utterance-item.is-current')?.textContent?.trim().slice(0, 36) || '',
      clock: document.querySelector('.timeline-current')?.textContent?.trim() || '',
    };
  })()`)
  const targetSeek = expected?.seek_ms ?? 0
  const blocked = seek1.feedback.includes('浏览器阻止')
  check('点击证据后仅 1 张卡片选中且有明显边框', seek1.selectedCount === 1 && (seek1.borderColor.includes('31, 28, 23') || seek1.borderColor.includes('181, 69, 44') || seek1.borderColor.includes('79, 70, 229') || seek1.boxShadow.includes('31, 28, 23') || seek1.boxShadow.includes('79, 70, 229')), `selected=${seek1.selectedCount} border=${seek1.borderColor} shadow=${String(seek1.boxShadow).slice(0, 60)}`)
  check('seeked 后校验位置误差 ≤ 1s 并尝试播放', (seek1.feedback.includes('已定位到') || seek1.feedback.includes('已跳到')) && (blocked || seek1.feedback.includes('已开始播放') || seek1.feedback.includes('已尝试')), seek1.feedback || '无反馈文本')
  check('播放位置落在目标 seek_ms 附近（首条）', Math.abs(seek1.currentMs - targetSeek) <= 3500, `目标=${targetSeek}ms 实际=${seek1.currentMs}ms`)
  check('未选中时无卡片高亮（仅当前卡片）', seek1.selectedCount === 1)
  if (!blocked) {
    check('未阻止自动播放时 video 正在播放', seek1.paused === false, `paused=${seek1.paused}`)
  } else {
    check('自动播放被拒时保留位置并给出点播放提示', seek1.feedback.includes('请点击播放器上的播放按钮'), seek1.feedback.slice(-40))
  }
  await sleep(950)
  const seek2 = await evaluate(`(() => { const v = document.querySelector('.player-video'); return { currentMs: v ? Math.round(v.currentTime * 1000) : -1, paused: v ? v.paused : null }; })()`)
  if (!blocked) {
    check('timeupdate 只读位置：播放继续前进、没有反复 set currentTime', seek2.currentMs > seek1.currentMs + 250, `第一次=${seek1.currentMs}ms → 第二次=${seek2.currentMs}ms`)
    check('播放时按 currentTime 高亮字幕/当前时间', seek1.activeUtterance.length > 0 || seek1.clock.includes('00:4'), `active="${seek1.activeUtterance}" clock="${seek1.clock}"`)
  }
  await evaluate(`document.querySelector('.player-video')?.pause()`)
  await sleep(350)
  const selectLayout = await evaluate(`(() => { const tb = document.querySelector('.topbar')?.getBoundingClientRect(); const panel = document.querySelector('.player-panel'); const video = document.querySelector('.player-video')?.getBoundingClientRect(); return { scrollY: Math.round(window.scrollY), topbarTop: tb ? Math.round(tb.top) : null, panelScrollTop: panel?.scrollTop ?? 0, videoBottom: video ? Math.round(video.bottom) : null, videoTop: video ? Math.round(video.top) : null }; })()`)
  console.log(`  · 选中 OCR 证据后布局：scrollY=${selectLayout.scrollY} topbarTop=${selectLayout.topbarTop} playerPanelScrollTop=${selectLayout.panelScrollTop} video=${selectLayout.videoTop}..${selectLayout.videoBottom}`)
  check('选中 OCR 证据只滚动「关键画面」列表内部，不把整页/播放器顶出视口', selectLayout.scrollY === 0 && selectLayout.panelScrollTop >= 0 && selectLayout.videoTop >= 0 && selectLayout.videoBottom <= 768 && selectLayout.panelScrollTop === 0, `scrollY=${selectLayout.scrollY} panelScrollTop=${selectLayout.panelScrollTop} video=${selectLayout.videoTop}..${selectLayout.videoBottom}`)
  await evaluate(`window.scrollTo({ top: 0, behavior: 'instant' })`)
  await sleep(350)
  await screenshot(`${TAG}-watch-seek.png`)
  await evaluate(`document.querySelector('.evidence-card.is-selected')?.scrollIntoView({ block: 'center', behavior: 'instant' })`)
  await sleep(550)
  const sticky = await evaluate(`(() => { const tb = document.querySelector('.topbar')?.getBoundingClientRect(); const panel = document.querySelector('.player-panel'); return { scrollY: Math.round(window.scrollY), topbarTop: tb ? Math.round(tb.top) : null, panelScrollTop: panel?.scrollTop ?? 0 }; })()`)
  await screenshot(`${TAG}-watch-detail.png`)
  await evaluate(`window.scrollTo({ top: 0, behavior: 'instant' })`)
  await sleep(250)
  const selectedStyle = await evaluate(`(() => { const card = document.querySelector('.evidence-card.is-selected'); if (!card) return null; const s = getComputedStyle(card); return { borderColor: s.borderColor, boxShadow: s.boxShadow.slice(0, 80) }; })()`)
  check('选中卡片保留明显边框（视觉选中态）', Boolean(selectedStyle && (selectedStyle.borderColor.includes('31, 28, 23') || selectedStyle.borderColor.includes('181, 69, 44') || selectedStyle.borderColor.includes('79, 70, 229'))), JSON.stringify(selectedStyle))
  console.log(`  · 手动滚到选中卡片后：scrollY=${sticky.scrollY} topbarTop=${sticky.topbarTop}（品牌栏吸顶诊断）`)

  /* Enter 检索 + 输入法 composing 防误触 + 空查询校验 */
  const query2 = String(args.query2 || '为什么训练变好了，新数据却更差')
  await setInputValue(query2)
  await evaluate(`document.querySelector('.query-input')?.dispatchEvent(new CompositionEvent('compositionstart', { bubbles: true, data: '' }))`)
  await dispatchEnter(true)
  await sleep(650)
  const duringIme = await evaluate(`(() => ({ submitted: document.querySelector('.results-query')?.textContent?.trim() || '', cards: document.querySelectorAll('.evidence-card').length, feedback: document.querySelector('.seek-feedback')?.textContent || '' }))()`)
  check('输入法 composing 时按 Enter 不误触发检索', duringIme.cards > 0 && !duringIme.submitted.includes(query2), `结果仍为：“${duringIme.submitted}”`)
  await evaluate(`document.querySelector('.query-input')?.dispatchEvent(new CompositionEvent('compositionend', { bubbles: true, data: ${JSON.stringify(query2)} }))`)
  await dispatchEnter(false)
  await waitSearchDone(query2, 25000)
  const search2Dom = await evaluate(`(() => ({ query: document.querySelector('.results-query')?.textContent?.trim() || '', cards: document.querySelectorAll('.evidence-card').length, selected: document.querySelectorAll('.evidence-card.is-selected').length, expanded: document.querySelectorAll('.ev-detail').length, feedback: !!document.querySelector('.seek-feedback'), status: document.querySelector('.result-status')?.textContent?.trim() || '' }))()`)
  check('Enter 提交新检索并刷新结果', search2Dom.query.includes(query2) && search2Dom.cards > 0, `“${search2Dom.query}” cards=${search2Dom.cards} status=${search2Dom.status}`)
  check('新检索清除旧选中 / 旧展开 / 旧定位反馈', search2Dom.selected === 0 && search2Dom.expanded === 0 && search2Dom.feedback === false)
  await evaluate(`window.scrollTo({ top: 0, behavior: 'instant' })`)
  await sleep(450)
  await screenshot(`${TAG}-watch-query2.png`)

  await setInputValue('   ')
  await dispatchEnter(false)
  await sleep(450)
  const emptyQuery = await evaluate(`(() => ({ error: document.querySelector('.field-error')?.textContent?.trim() || '', cards: document.querySelectorAll('.evidence-card').length, query: document.querySelector('.results-query')?.textContent?.trim() || '' }))()`)
  check('空查询不发请求并给出内联提示', emptyQuery.error.includes('请输入问题或关键词') && emptyQuery.cards > 0, `error="${emptyQuery.error}"`)

  /* 视频库：点击「刷新」只刷新数据，不应把已加载的真实首帧封面打回首字占位 */
  await navigate(`${BASE}/`)
  await waitFor(`document.querySelectorAll('.cover.is-video-ready').length >= 1`, '视频库封面首帧加载', 15000).catch(() => {})
  await sleep(1500)
  const coverBefore = await evaluate(`({ ready: document.querySelectorAll('.cover.is-video-ready').length, total: document.querySelectorAll('.cover').length })`)
  await evaluate(`document.querySelector('.toolbar-refresh')?.click()`)
  await sleep(1200)
  const coverAfter = await evaluate(`({ ready: document.querySelectorAll('.cover.is-video-ready').length, total: document.querySelectorAll('.cover').length, notice: document.querySelector('.notice-banner')?.textContent?.trim() || '' })`)
  check('刷新列表不丢已加载的真实封面', coverBefore.ready > 0 && coverAfter.ready >= coverBefore.ready && coverAfter.total === coverBefore.total, `before=${coverBefore.ready}/${coverBefore.total} after=${coverAfter.ready}/${coverAfter.total}`)

  /* 搜索错误 / 空结果由 mock 套件覆盖；此处检查真实页无 JS 异常 */
  check('真实后端工作台无页面 JS 异常 / console.error', pageErrors.length === 0 && consoleErrors.length === 0, [...pageErrors, ...consoleErrors].slice(0, 2).join(' | '))
}

/* ========================================================================== */
/* mock 套件：单通道禁用 / 空结果 / 过期响应 / 实验筛选展开 / 重试 / 上传          */
/* ========================================================================== */

async function mockSuite() {
  console.log(`\n=== mock 套件：${BASE} ===`)

  /* 1. 单通道视频：asr 模式禁用 + 提示 */
  const blindSearch = await api('/api/videos/blind-ocr/search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query: '召回率', mode: 'asr', top_k: 3 }),
  })
  check('mock：单通道视频 asr 检索返回 409 CHANNEL_UNAVAILABLE', blindSearch.status === 409 && blindSearch.body?.code === 'CHANNEL_UNAVAILABLE', JSON.stringify(blindSearch.body))
  await navigate(`${BASE}/watch/blind-ocr?q=${encodeURIComponent('注意力机制')}&mode=fusion`)
  await waitFor(`!!document.querySelector('.evidence-card, .empty-result, .search-error, .process-card')`, 'blind-ocr 检索完成')
  await sleep(500)
  const blind = await evaluate(`(() => ({
    disabled: [...document.querySelectorAll('.mode-btn')].filter((b) => b.disabled).map((b) => b.textContent.replace(/\\s+/g, ' ').trim()),
    enabled: [...document.querySelectorAll('.mode-btn')].filter((b) => !b.disabled).map((b) => b.textContent.replace(/\\s+/g, ' ').trim()),
    hint: document.querySelector('.mode-note')?.textContent?.replace(/\\s+/g, ' ').trim() || '',
    cards: document.querySelectorAll('.evidence-card').length,
    status: document.querySelector('.result-status')?.textContent?.trim() || '',
    error: document.querySelector('.search-error-msg')?.textContent?.trim() || '',
  }))()`)
  check('仅含 ocr 通道时「仅语音」按钮被禁用', blind.disabled.length === 1 && blind.disabled[0].includes('仅语音'), JSON.stringify(blind.disabled))
  check('禁用模式给出文字提示（不只靠颜色）', blind.hint.includes('仅含画面通道') && blind.hint.includes('仅语音'), blind.hint)
  check('单通道下 fusion 仍可用并返回证据', blind.enabled.some((name) => name.includes('语音+画面')) && blind.cards > 0 && !blind.error, `cards=${blind.cards} status=${blind.status}`)

  /* 2. 空结果状态 */
  await navigate(`${BASE}/watch/demo-90s?q=${encodeURIComponent('校园停车费是多少')}&mode=fusion`)
  await waitFor(`!!document.querySelector('.empty-result, .evidence-card, .search-error')`, '空结果检索')
  await sleep(400)
  const emptyResult = await evaluate(`(() => ({ empty: !!document.querySelector('.empty-result'), title: document.querySelector('.empty-result h3')?.textContent?.trim() || '', text: document.querySelector('.empty-result')?.textContent?.replace(/\\s+/g, ' ').trim() || '', actions: [...document.querySelectorAll('.empty-actions button')].map((b) => b.textContent.trim()), status: document.querySelector('.result-status')?.textContent?.trim() || '' }))()`)
  check('empty 状态显示「没有找到证据」与换说法/换模式引导', emptyResult.empty && emptyResult.title.includes('没有找到证据') && emptyResult.text.includes('可以换个说法或切换模式') && emptyResult.actions.length > 0, `status=${emptyResult.status} actions=${emptyResult.actions.join(' / ')}`)

  /* 3. 快速重复检索：旧响应不能覆盖新结果（mock 对含「慢」的查询延迟 900ms） */
  await navigate(`${BASE}/watch/demo-90s`)
  await waitFor(`!!document.querySelector('.query-input')`, '工作台就绪')
  await setInputValue('慢 早停')
  await dispatchEnter(false)
  await sleep(120)
  await setInputValue('Early Stopping')
  await dispatchEnter(false)
  await waitSearchDone('Early Stopping', 12000)
  await sleep(1400)
  const stale = await evaluate(`(() => ({ query: document.querySelector('.results-query')?.textContent?.trim() || '', cards: document.querySelectorAll('.evidence-card').length, loading: !!document.querySelector('.result-loading'), error: document.querySelector('.search-error-msg')?.textContent?.trim() || '' }))()`)
  check('快速重复检索：后发请求的结果不被过期慢响应覆盖', stale.query.includes('Early Stopping') && !stale.query.includes('慢') && stale.cards > 0 && !stale.loading && !stale.error, `最终 query=“${stale.query}” cards=${stale.cards}`)

  /* 4. 实验页：表格 / 矩阵 / 筛选 / 失败标记 / 展开 / 链接 */
  const exp = await api('/api/experiments/latest')
  const expData = exp.body
  await navigate(`${BASE}/experiments`)
  await waitFor(`!!document.querySelector('.run-card')`, '实验页渲染')
  await sleep(450)
  const expView = await evaluate(`(() => ({
    rows: document.querySelectorAll('.metrics-table tbody tr').length,
    text: document.querySelector('.metrics-table')?.textContent?.replace(/\\s+/g, ' ').trim() || '',
    thresholds: [...document.querySelectorAll('.threshold-chip')].map((el) => el.textContent.replace(/\\s+/g, ' ').trim()),
    matrixRows: document.querySelectorAll('.matrix-table tbody tr').length,
    matrixHeads: [...document.querySelectorAll('.matrix-table thead th')].map((el) => el.textContent.replace(/\\s+/g, ' ').trim()),
    trialRows: document.querySelectorAll('.trial-row').length,
    runId: document.querySelector('.run-id')?.textContent?.trim() || '',
  }))()`)
  const allMetrics = (expData?.metrics || []).filter((m) => m.group === 'all')
  const pct = (value) => (value === null || value === undefined ? '—' : `${(value * 100).toFixed(1)}%`)
  check('实验页核心对照表 4 行（keyword/asr/ocr/fusion）', expView.rows === 4, `rows=${expView.rows}`)
  const kwMetric = allMetrics.find((m) => m.mode === 'keyword')
  check('核心对照表数值来自接口（keyword Hit@1/Hit@3）', kwMetric && expView.text.includes(pct(kwMetric.hit_at_1)) && expView.text.includes(pct(kwMetric.hit_at_3)), `接口 ${pct(kwMetric?.hit_at_1)} / ${pct(kwMetric?.hit_at_3)}`)
  check('阈值 4 个模式均展示（含 run_id）', expView.thresholds.length === 4 && expView.thresholds.every((t) => /\d\.\d{3}|未校准|未提供/.test(t)) && expView.runId.includes('mock'), `${expView.thresholds.join(' | ')}`)
  check('分题型矩阵 4 行 × 5 题型（含无答案误报率列）', expView.matrixRows === 4 && expView.matrixHeads.length === 6 && expView.matrixHeads.some((t) => t.includes('无答案') && t.includes('误报率')), `heads=${expView.matrixHeads.length}`)
  check('逐题明细默认全部 120 行', expView.trialRows === expData.trials.length && expView.trialRows === 120, `rows=${expView.trialRows} trials=${expData.trials.length}`)

  /* 矩阵 Hit@1 → Hit@3 */
  await evaluate(`[...document.querySelectorAll('.toggle-btn')].find((b) => b.textContent.trim() === 'Hit@3')?.click()`)
  await sleep(350)
  const matrix3 = await evaluate(`(() => ({ activeToggle: [...document.querySelectorAll('.toggle-btn')].filter((b) => b.classList.contains('is-active')).map((b) => b.textContent.trim()), text: document.querySelector('.matrix-table')?.textContent?.replace(/\\s+/g, ' ').trim() || '' }))()`)
  const fusionExact = (expData.metrics || []).find((m) => m.group === 'exact' && m.mode === 'fusion')
  check('分题型矩阵可切换 Hit@3 且数值更新', matrix3.activeToggle.includes('Hit@3') && matrix3.text.includes(pct(fusionExact?.hit_at_3)), `active=${matrix3.activeToggle.join(',')} fusion/exact Hit@3=${pct(fusionExact?.hit_at_3)}`)
  await evaluate(`[...document.querySelectorAll('.toggle-btn')].find((b) => b.textContent.trim() === 'Hit@1')?.click()`)

  /* 模式筛选 */
  await evaluate(`[...document.querySelectorAll('.filter-chip')].find((b) => b.textContent.replace(/\\s+/g, ' ').includes('仅语音') && b.textContent.includes('asr'))?.click()`)
  await sleep(450)
  const modeFiltered = await evaluate(`(() => ({ rows: document.querySelectorAll('.trial-row').length, modes: [...document.querySelectorAll('.trial-row .mode-tag')].map((el) => el.textContent.replace(/\\s+/g, ' ').trim()), failureCount: document.querySelector('.filter-chip--fail .filter-count')?.textContent?.trim() || '' }))()`)
  check('按「仅语音 asr」筛选后仅 30 行', modeFiltered.rows === 30 && modeFiltered.modes.every((m) => m.includes('仅语音') && m.includes('asr')), `rows=${modeFiltered.rows}`)

  /* 只看失败 */
  await evaluate(`[...document.querySelectorAll('.filter-chip')].find((b) => b.textContent.replace(/\\s+/g, ' ').trim().startsWith('全部'))?.click()`)
  await sleep(300)
  await evaluate(`document.querySelector('.filter-chip--fail')?.click()`)
  await sleep(450)
  const expectedFailures = expData.trials.filter((trial) => trial.hit1 === false).length
  const failures = await evaluate(`(() => ({ rows: document.querySelectorAll('.trial-row').length, allFail: [...document.querySelectorAll('.trial-row')].every((row) => row.classList.contains('is-failure') && row.querySelector('td:nth-child(5) .hit--no')), resultText: document.querySelector('.filter-result')?.textContent?.replace(/\\s+/g, ' ').trim() || '', failCountText: document.querySelector('.filter-chip--fail .filter-count')?.textContent?.trim() || '' }))()`)
  check('「只看失败样例」行数 = 接口 hit1=false 题数，且每行红色标记 + ✗ 未命中', failures.rows === expectedFailures && failures.rows > 0 && failures.allFail, `rows=${failures.rows} 接口失败=${expectedFailures} (${failures.resultText})`)
  check('失败样例计数与筛选结果一致', failures.failCountText === String(expectedFailures), `chip=${failures.failCountText}`)
  await evaluate(`(() => { const el = document.querySelector('.trials-table'); if (el) window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 68, behavior: 'instant' }); })()`)
  await sleep(500)
  await screenshot(`${TAG}-experiments-failures.png`)

  /* 展开详情 */
  const firstExpand = await evaluate(`(() => { document.querySelector('.row-expand')?.click(); return true; })()`)
  await waitFor(`!!document.querySelector('.trial-detail')`, '逐题详情展开')
  const detail = await evaluate(`(() => { const d = document.querySelector('.trial-detail'); return { text: d?.textContent?.replace(/\\s+/g, ' ').trim() || '', hits: d?.querySelectorAll('.td-hit').length || 0, intervals: d?.querySelectorAll('.interval-chip').length || 0 }; })()`)
  check('逐题行可展开：显示 interval / hits / error_ms / latency_ms', firstExpand && detail.text.includes('intervals_ms') && detail.text.includes('hits') && detail.hits > 0 && detail.text.includes('error_ms') && detail.text.includes('latency_ms'), `hits=${detail.hits} intervals=${detail.intervals}`)
  check('展开的标注区间按时间格式展示', detail.intervals > 0 || detail.text.includes('无答案题'), `intervals=${detail.intervals}`)
  await evaluate(`document.querySelector('.trial-detail')?.scrollIntoView({ block: 'center', behavior: 'instant' })`)
  await sleep(500)
  await screenshot(`${TAG}-experiments-detail.png`)

  /* 清除筛选 + 查看视频链接 */
  await evaluate(`document.querySelector('.filter-reset')?.click()`)
  await sleep(400)
  const resetInfo = await evaluate(`(() => ({ rows: document.querySelectorAll('.trial-row').length, href: document.querySelector('.trial-link')?.getAttribute('href') || '', resetGone: !document.querySelector('.filter-reset') }))()`)
  check('清除筛选恢复 120 行', resetInfo.rows === 120 && resetInfo.resetGone, `rows=${resetInfo.rows}`)
  check('「查看视频」链接带 q= 与 mode=，指向 /watch/:id', resetInfo.href.startsWith('/watch/demo-90s?q=') && resetInfo.href.includes('&mode='), resetInfo.href.slice(0, 100))
  check('实验页无页面 JS 异常 / console.error', pageErrors.length === 0 && consoleErrors.length === 0, [...pageErrors, ...consoleErrors].slice(0, 2).join(' | '))

  /* 5. 失败视频重试 → 轮询 → ready（UI） */
  await navigate(`${BASE}/`)
  await waitFor(`!!document.querySelector('.video-card.is-failed')`, '视频库出现失败卡片')
  await sleep(350)
  const beforeRetry = await evaluate(`(() => {
    const card = document.querySelector('.video-card.is-failed');
    return {
      cards: document.querySelectorAll('.video-card').length,
      failed: document.querySelectorAll('.video-card.is-failed').length,
      code: card?.querySelector('.fail-head .code-chip')?.textContent?.trim() || '',
      message: card?.querySelector('.fail-msg')?.textContent?.replace(/\\s+/g, ' ').trim() || '',
      warnings: [...(card?.querySelectorAll('.warn-list li') || [])].map((el) => el.textContent.trim()),
      retryButton: card?.querySelector('.video-actions button')?.textContent?.replace(/\\s+/g, ' ').trim() || '',
    };
  })()`)
  check('失败卡片展示 error_code / error_message / warnings 与重试按钮', beforeRetry.failed === 1 && beforeRetry.code === 'ASR_FAILED' && (beforeRetry.message.includes('exit code') || beforeRetry.message.includes('退出码')) && beforeRetry.warnings.some((w) => w.includes('已跳过时长')) && beforeRetry.retryButton.includes('重试解析'), `${beforeRetry.code} | ${beforeRetry.message.slice(0, 34)}… | warnings=${beforeRetry.warnings.length} | btn=${beforeRetry.retryButton}`)
  await evaluate(`document.querySelector('.video-card.is-failed .video-actions button')?.click()`)
  const observed = []
  const started = Date.now()
  let retryDone = false
  while (Date.now() - started < 16000) {
    const state = await evaluate(`(() => {
      const card = [...document.querySelectorAll('.video-card')].find((el) => el.textContent.includes('第 2 组汇报'));
      if (!card) return { cls: 'missing' };
      return { cls: card.className, text: card.querySelector('.video-state')?.textContent?.replace(/\\s+/g, ' ').trim().slice(0, 110) || '', btn: card.querySelector('.video-actions button')?.textContent?.trim() || '' };
    })()`)
    const sig = `${state.cls}|${state.text}`
    if (!observed.some((item) => item.sig === sig)) observed.push({ sig, at: Date.now() - started, cls: state.cls, text: state.text, btn: state.btn })
    if (state.cls.includes('is-ready')) {
      retryDone = true
      break
    }
    await sleep(260)
  }
  const sawIntermediate = observed.some((item) => /is-(queued|processing)/.test(item.cls))
  check('重试后 UI 先出现排队/解析中状态（1s 轮询）', sawIntermediate, observed.map((item) => `${item.at}ms:${item.cls.replace('video-card ', '')}`).join(' → '))
  check('重试任务轮询到 ready 后卡片自动变为可打开', retryDone, observed.map((item) => item.cls.replace('video-card ', '')).join(' → '))
  if (retryDone) {
    const after = await evaluate(`(() => { const card = [...document.querySelectorAll('.video-card')].find((el) => el.textContent.includes('第 2 组汇报')); return { ready: card?.classList.contains('is-ready'), hasOpen: card?.textContent.includes('打开工作台') || false, channels: card?.querySelector('.channels')?.textContent?.replace(/\\s+/g, ' ').trim() || '' }; })()`)
    check('重试就绪后卡片显示可用通道与「打开工作台」', after.ready && after.hasOpen && after.channels.includes('语音') && after.channels.includes('画面'), after.channels)
    const readyVideo = await api('/api/videos/failed-sample')
    check('重试后视频 active_rev / channels 已更新', readyVideo.body?.latest_job?.state === 'ready' && Boolean(readyVideo.body?.active_rev) && (readyVideo.body?.channels || []).includes('asr'), `state=${readyVideo.body?.latest_job?.state} rev=${readyVideo.body?.active_rev}`)
  }

  /* 6. 上传流程（隐藏 file input → 上传进度 → 新视频卡片 → 轮询到 ready → cache_hit 提示） */
  try {
    const samplePath = path.resolve(WEB_DIR, '..', 'samples', 'local', 'new_demo.mp4')
    if (!fs.existsSync(samplePath)) {
      console.log('  · 跳过上传测试：samples/local/new_demo.mp4 不存在')
    } else {
      const doc = await send('DOM.getDocument', { depth: -1 })
      const node = await send('DOM.querySelector', { nodeId: doc.root.nodeId, selector: 'input[type=file]' })
      await send('DOM.setFileInputFiles', { files: [samplePath], nodeId: node.nodeId })
      let sawProgress = false
      let uploadDone = false
      const uploadStart = Date.now()
      while (Date.now() - uploadStart < 16000) {
        const state = await evaluate(`(() => ({ progress: !!document.querySelector('.upload-panel'), cards: document.querySelectorAll('.video-card').length, first: document.querySelector('.video-card')?.textContent?.replace(/\\s+/g, ' ').trim().slice(0, 140) || '', cacheReady: !!document.querySelector('.video-card.is-ready .cache-hint') }))()`)
        if (state.progress) sawProgress = true
        if (state.cards >= 6 && state.first.includes('new_demo') && state.cacheReady) {
          uploadDone = true
          break
        }
        await sleep(180)
      }
      const uploadState = await evaluate(`(() => { const card = [...document.querySelectorAll('.video-card')].find((el) => el.textContent.includes('new_demo')); return { ready: card?.classList.contains('is-ready') || false, hint: card?.querySelector('.cache-hint')?.textContent?.replace(/\\s+/g, ' ').trim() || '', notice: document.querySelector('.notice-banner')?.textContent?.replace(/\\s+/g, ' ').trim() || '', channels: card?.querySelector('.channels')?.textContent?.replace(/\\s+/g, ' ').trim() || '' }; })()`)
      check('选择 MP4 后触发上传，新卡片进入列表并轮询到就绪', uploadDone, `progressSeen=${sawProgress} ready=${uploadState.ready} channels=${uploadState.channels}`)
      check('上传命中 cache_hit 时提示「已有可复用索引」', uploadState.hint.includes('已有可复用索引') || uploadState.notice.includes('已有可复用索引'), uploadState.hint || uploadState.notice)
    }
  } catch (error) {
    check('上传流程 CDP 驱动', false, error?.message || String(error))
  }

  check('mock 视频库流程无页面 JS 异常 / console.error', pageErrors.length === 0 && consoleErrors.length === 0, [...pageErrors, ...consoleErrors].slice(0, 2).join(' | '))
}

// Use a local fixture and release its reply only after navigating. Deliberately
// ignore the abort signal to exercise the guard even for already resolved fetches.
function practiceFixture() {
  localStorage.removeItem('timeseek.practice.v1.practice-test')
  const video = { id: 'practice-test', name: '练习测试', active_rev: 'r1' }
  const q = { id: 'first', type: 'judge', stem: '第一章的题', options: ['对', '不对'], answer: 0, basis: '原文' }
  const sections = [1, 2].map(index => ({
    index, title: '章节 ' + index, knowledge_points: ['原文'], questions: [q],
  }))
  const original = window.fetch
  window.fetch = async (input, init) => {
    const url = new URL(input.url || input, location.href)
    if (url.pathname.endsWith('/videos')) return Response.json({ items: [video] })
    if (url.pathname.endsWith('/practice')) {
      return Response.json({ video, sections, extension: { enabled: true, configured: true } })
    }
    if (url.pathname.endsWith('/practice/extension')) {
      await new Promise(resolve => { window.releaseExtension = resolve })
      return Response.json({ ...q, kind: 'extension', chapter: 1 })
    }
    if (init?.method === 'POST') throw new Error('Unexpected practice POST')
    return original(input, init)
  }
}

async function practiceSuite() {
  await send('Page.addScriptToEvaluateOnNewDocument', { source: '(' + practiceFixture.toString() + ')()' })
  for (const next of [false, true]) {
    await navigate(BASE + '/assistant')
    await waitFor("document.querySelector('.section-go')", '学习地图')
    await evaluate(`(async () => {
      const click = async selector => {
        const el = document.querySelector(selector)
        if (!el || el.disabled) throw new Error(selector)
        el.click()
        await Promise.resolve()
      }
      await click('.section-go')
      await click('.practice-actions .btn-primary')
      await click('.option')
      await click('.question-actions .btn-primary')
      await click('.question-actions .btn-primary')
      await click('.done-actions button:last-child')
      if (!window.releaseExtension) throw new Error('没有发起进阶题请求')
      await click('.done-actions ${next ? '.btn-primary' : '.btn-ghost'}')
      window.releaseExtension()
      await new Promise(resolve => setTimeout(resolve, 0))
    })()`)
    const state = await evaluate(`document.querySelector('${next ? '.section-head h2' : '.map-sub'}')?.textContent`)
    check(next ? '迟到的进阶题不覆盖下一章' : '迟到的进阶题不清空学习地图', state?.includes(next ? '章节 2' : '1 / 2'), state)
  }
}

try {
  await connect()
  if (SUITE === 'mock') await mockSuite()
  else if (SUITE === 'practice') await practiceSuite()
  else await realSuite()
} catch (error) {
  failed += 1
  checks.push({ name: '套件执行异常', ok: false, detail: error?.stack || String(error) })
  console.error('\n套件执行异常：', error?.stack || error)
} finally {
  const report = {
    suite: SUITE,
    base: BASE,
    tag: TAG,
    generated_at: new Date().toISOString(),
    passed: checks.filter((item) => item.ok).length,
    failed: checks.filter((item) => !item.ok).length,
    pageErrors: [...new Set(pageErrors)],
    consoleErrors: [...new Set(consoleErrors)],
    checks,
  }
  fs.writeFileSync(path.join(OUT_DIR, `e2e-report-${TAG}.json`), JSON.stringify(report, null, 2))
  console.log(`\n=== ${TAG} 套件：通过 ${report.passed} / ${report.passed + report.failed}；报告 screenshots/e2e-report-${TAG}.json ===`)
  cleanup()
  await sleep(250)
  process.exit(report.failed > 0 ? 1 : 0)
}
