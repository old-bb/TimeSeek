#!/usr/bin/env node
/**
 * TimeSeek 前端截图 / 走查脚本（仅开发用，不参与打包）。
 * 用本机 Edge headless + Chrome DevTools Protocol 截图 3 个页面（1366×768 视口 + 整页），
 * 并在控制台报告页面 JS 异常。
 *
 * 用法（在 web/ 目录）：
 *   node scripts/ui-capture.mjs --base http://127.0.0.1:8000 --prefix real
 *   node scripts/ui-capture.mjs --base http://127.0.0.1:8010 --prefix mock --video demo-90s
 *
 * 选项：
 *   --base     站点地址（默认 http://127.0.0.1:8000）
 *   --prefix   输出文件名前缀（默认 shot）
 *   --out      输出目录（默认 web/screenshots）
 *   --video    watch 页的视频 id（默认自动取 /api/videos 中第一条 ready 视频）
 *   --query    watch 页预填并自动检索的 query（默认「Early Stopping」；可用 ?q= 自动检索）
 *   --mode     检索模式 keyword/asr/ocr/fusion（默认 fusion）
 *   --no-full  只截 1366×768 视口，不截整页
 *
 * 说明：脚本不修改任何站点数据，只做 GET 页面与页面内检索（POST /search 是只读检索）。
 */
import { spawn, spawnSync } from 'node:child_process'
import fs from 'node:fs'
import net from 'node:net'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const WEB_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')

function parseArgs(argv) {
  const out = {}
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i]
    if (!arg.startsWith('--')) continue
    const key = arg.slice(2)
    if (key === 'no-full') {
      out[key] = true
      continue
    }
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
const BASE = String(args.base || 'http://127.0.0.1:8000').replace(/\/+$/, '')
const PREFIX = String(args.prefix || 'shot')
const OUT_DIR = path.resolve(WEB_DIR, String(args.out || 'screenshots'))
const EDGE_PATH =
  process.env.EDGE_PATH || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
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

if (!fs.existsSync(EDGE_PATH)) {
  console.error(`未找到 Edge：${EDGE_PATH}；可用 EDGE_PATH 环境变量指定。`)
  process.exit(1)
}
fs.mkdirSync(OUT_DIR, { recursive: true })
const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), 'ts-edge-'))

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
    if (edge.pid) {
      if (process.platform === 'win32') {
        spawnSync('taskkill', ['/PID', String(edge.pid), '/T', '/F'], { stdio: 'ignore' })
      } else {
        edge.kill('SIGKILL')
      }
    }
  } catch {
    /* ignore */
  }
  try {
    fs.rmSync(profileDir, { recursive: true, force: true })
  } catch {
    /* ignore */
  }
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
  if (!wsUrl) throw new Error('无法连接 Edge 远程调试端口（CDP）')
  ws = new WebSocket(wsUrl)
  await new Promise((resolve, reject) => {
    ws.addEventListener('open', () => resolve(), { once: true })
    ws.addEventListener('error', () => reject(new Error('CDP WebSocket 连接失败')), { once: true })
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
      if (message.error) entry.reject(new Error(`${message.error.message || 'CDP error'}`))
      else entry.resolve(message.result)
      return
    }
    if (message.method === 'Runtime.exceptionThrown') {
      const details = message.params?.exceptionDetails
      pageErrors.push(details?.exception?.description || details?.text || '未知页面异常')
    }
    if (message.method === 'Runtime.consoleAPICalled' && message.params?.type === 'error') {
      const text = (message.params.args || [])
        .map((item) => item.value ?? item.description ?? '')
        .join(' ')
      consoleErrors.push(text)
    }
  })
  await send('Page.enable')
  await send('Runtime.enable')
  await send('Emulation.setDeviceMetricsOverride', {
    width: WIDTH,
    height: HEIGHT,
    deviceScaleFactor: 1,
    mobile: false,
  })
}

function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++seq
    pending.set(id, { resolve, reject })
    ws.send(JSON.stringify({ id, method, params }))
  })
}

async function evaluate(expression) {
  const result = await send('Runtime.evaluate', {
    expression,
    awaitPromise: true,
    returnByValue: true,
  })
  if (result.exceptionDetails) {
    throw new Error(result.exceptionDetails.text || '页面脚本执行出错')
  }
  return result.result?.value
}

async function waitFor(expression, label, timeoutMs = 20000) {
  const started = Date.now()
  let lastError = null
  while (Date.now() - started < timeoutMs) {
    try {
      const ok = await evaluate(`(() => { try { return Boolean(${expression}); } catch (error) { return false; } })()`)
      if (ok) return
    } catch (error) {
      lastError = error
    }
    await sleep(180)
  }
  throw new Error(`等待超时（${label}）：${lastError?.message || expression}`)
}

async function navigate(url) {
  pageErrors.length = 0
  consoleErrors.length = 0
  await send('Page.navigate', { url })
  await waitFor(`document.readyState === 'complete'`, '页面加载')
}

async function screenshot(fileName, fullPage = false) {
  const filePath = path.join(OUT_DIR, fileName)
  if (!fullPage) {
    const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false })
    fs.writeFileSync(filePath, Buffer.from(shot.data, 'base64'))
    console.log(`  ✓ ${path.relative(WEB_DIR, filePath)}`)
    return
  }
  await evaluate('window.scrollTo(0, 0)')
  const metrics = await send('Page.getLayoutMetrics')
  const size = metrics.cssContentSize || metrics.contentSize
  const height = Math.max(HEIGHT, Math.min(14000, Math.ceil(size.height)))
  await send('Emulation.setDeviceMetricsOverride', {
    width: WIDTH,
    height,
    deviceScaleFactor: 1,
    mobile: false,
  })
  await sleep(320)
  const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true })
  fs.writeFileSync(filePath, Buffer.from(shot.data, 'base64'))
  await send('Emulation.setDeviceMetricsOverride', {
    width: WIDTH,
    height: HEIGHT,
    deviceScaleFactor: 1,
    mobile: false,
  })
  await evaluate('window.scrollTo(0, 0)')
  console.log(`  ✓ ${path.relative(WEB_DIR, filePath)} (${WIDTH}×${height})`)
}

function reportPageErrors(label) {
  if (pageErrors.length) {
    console.log(`  ! ${label} 页面异常：`)
    for (const text of [...new Set(pageErrors)]) console.log(`    - ${text.split('\n')[0]}`)
  }
  if (consoleErrors.length) {
    console.log(`  ! ${label} console.error：`)
    for (const text of [...new Set(consoleErrors)]) console.log(`    - ${text}`)
  }
  if (!pageErrors.length && !consoleErrors.length) console.log(`  · ${label}：无页面 JS 异常 / console.error`)
}

async function main() {
  await connect()
  const full = !args['no-full']

  /* 1. 视频库 */
  console.log('\n[1/3] 视频库 /')
  await navigate(`${BASE}/`)
  await waitFor(
    `document.querySelectorAll('.video-card').length > 0 || !!document.querySelector('.empty-panel') || !!document.querySelector('.state-panel')`,
    '视频库渲染',
  )
  await sleep(1500)
  await screenshot(`${PREFIX}-library.png`)
  if (full) await screenshot(`${PREFIX}-library-full.png`, true)
  reportPageErrors('视频库')

  /* 2. 工作台 */
  let videoId = args.video
  if (!videoId) {
    try {
      const response = await fetch(`${BASE}/api/videos`)
      const data = await response.json()
      const ready = (data.items || []).find((item) => item.latest_job?.state === 'ready')
      videoId = ready?.id || data.items?.[0]?.id || ''
    } catch {
      videoId = ''
    }
  }
  const query = String(args.query || 'Early Stopping')
  const mode = String(args.mode || 'fusion')
  console.log(`\n[2/3] 证据工作台 /watch/${videoId || '(未找到视频)'}  q=${query}  mode=${mode}`)
  if (videoId) {
    const watchUrl = `${BASE}/watch/${encodeURIComponent(videoId)}?q=${encodeURIComponent(query)}&mode=${encodeURIComponent(mode)}`
    await navigate(watchUrl)
    await waitFor(
      `!!document.querySelector('.evidence-card, .empty-result, .search-error, .process-card, .watch-head')`,
      '工作台渲染',
      25000,
    )
    try {
      await waitFor(
        `!!document.querySelector('.evidence-card, .empty-result, .search-error, .process-card')`,
        '自动检索完成',
        25000,
      )
    } catch {
      /* 若当前状态是处理中/失败也截图留证 */
    }
    await sleep(1300)
    await screenshot(`${PREFIX}-watch.png`)
    if (full) await screenshot(`${PREFIX}-watch-full.png`, true)
    const state = await evaluate(`(() => {
      const cards = document.querySelectorAll('.evidence-card').length
      const status = document.querySelector('.result-status')?.textContent?.trim() || ''
      const empty = !!document.querySelector('.empty-result')
      const err = document.querySelector('.search-error-msg')?.textContent?.trim() || ''
      const phase = document.querySelector('.watch-head .badge')?.textContent?.trim() || ''
      return { cards, status, empty, err, phase, title: document.title }
    })()`)
    console.log('  · 工作台状态：', JSON.stringify(state))
    reportPageErrors('工作台')
  }

  /* 3. 实验报告 */
  console.log('\n[3/3] 实验报告 /experiments')
  await navigate(`${BASE}/experiments`)
  await waitFor(
    `!!document.querySelector('.run-card, .exp-empty, .exp-state')`,
    '实验报告渲染',
  )
  await sleep(600)
  const expState = await evaluate(
    `(() => document.querySelector('.run-card') ? 'ready' : document.querySelector('.exp-empty') ? 'empty' : 'error')()`,
  )
  const expSuffix = expState === 'ready' ? '' : `-${expState}`
  await screenshot(`${PREFIX}-experiments${expSuffix}.png`)
  if (full) await screenshot(`${PREFIX}-experiments${expSuffix}-full.png`, true)
  console.log('  · 实验页状态：', expState)
  reportPageErrors('实验报告')

  /* 4. 配套讲义 */
  if (videoId) {
    console.log(`\n[4/5] 配套讲义 /handout/${videoId}`)
    await navigate(`${BASE}/handout/${encodeURIComponent(videoId)}`)
    await waitFor(`!!document.querySelector('.book-chapter')`, '配套讲义渲染', 30000)
    await sleep(1200)
    await screenshot(`${PREFIX}-handout.png`)
    if (full) await screenshot(`${PREFIX}-handout-full.png`, true)
    const handoutState = await evaluate(`(() => ({
      chapters: document.querySelectorAll('.book-chapter').length,
      toc: document.querySelectorAll('.book-toc .toc-link').length,
      frames: document.querySelectorAll('.chapter-figure img').length,
      downloads: document.querySelectorAll('.toolbar-actions a[download]').length,
      title: document.title,
    }))()`)
    console.log('  · 讲义状态：', JSON.stringify(handoutState))
    reportPageErrors('配套讲义')
  }

  /* 5. AI 助教（知识点闯关为主；问一句 / 排个计划为二级入口） */
  console.log('\n[5/5] AI 助教 /assistant')
  await navigate(`${BASE}/assistant`)
  await waitFor(`document.querySelectorAll('#assistant-video option').length > 1`, '助教视频载入', 20000)
  await waitFor(`document.querySelectorAll('.practice .section-go').length > 0`, '知识点闯关载入', 20000)
  await sleep(600)
  await screenshot(`${PREFIX}-assistant.png`)
  if (full) await screenshot(`${PREFIX}-assistant-full.png`, true)
  const practiceState = await evaluate(`(() => ({
    sections: document.querySelectorAll('.section-row').length,
    current: document.querySelector('.section-row.is-current h3')?.textContent?.trim() || '',
    points: [...document.querySelectorAll('.section-row')].map((row) => row.querySelector('.section-meta')?.textContent?.trim() || '').slice(0, 2),
  }))()`)
  console.log('  · 闯关地图状态：', JSON.stringify(practiceState))
  await evaluate(`document.querySelector('.section-go:not([disabled])')?.click()`)
  await waitFor(`!!document.querySelector('.knowledge-card')`, '章节知识点', 10000)
  await evaluate(`[...document.querySelectorAll('.practice-actions .btn')].find((b) => b.textContent?.includes('开始答题'))?.click()`)
  await waitFor(`!!document.querySelector('.question-card')`, '闯关题目', 10000)
  await sleep(500)
  await screenshot(`${PREFIX}-assistant-question.png`)
  const questionState = await evaluate(`(() => ({
    stem: document.querySelector('.question-stem')?.textContent?.trim()?.slice(0, 50) || '',
    options: [...document.querySelectorAll('.question-card .option')].map((b) => b.textContent?.trim()).slice(0, 4),
  }))()`)
  console.log('  · 闯关题目状态：', JSON.stringify(questionState))
  reportPageErrors('AI 助教 · 知识点闯关')

  await navigate(`${BASE}/assistant`)
  await waitFor(`document.querySelectorAll('#assistant-video option').length > 1`, '助教视频载入（问一句）', 20000)
  await evaluate(`[...document.querySelectorAll('.greet-link')].find((b) => b.textContent?.includes('问一句'))?.click()`)
  await waitFor(`!!document.querySelector('.example-chip')`, '问一句表单', 10000)
  await evaluate(`document.querySelector('.example-chip')?.click()`)
  await sleep(200)
  await evaluate(`document.querySelector('.ask-btn')?.click()`)
  await waitFor(`!!document.querySelector('.result-area .answer-card')`, '答疑评议完成', 60000)
  await sleep(900)
  await screenshot(`${PREFIX}-assistant-qa.png`)
  if (full) await screenshot(`${PREFIX}-assistant-qa-full.png`, true)
  const qaState = await evaluate(`(() => ({
    verdict: document.querySelector('.answer-kicker')?.textContent?.trim() || '',
    agents: document.querySelectorAll('.crew-card').length,
    evidence: document.querySelectorAll('.source-row').length,
    answer: (document.querySelector('.answer-body')?.textContent || '').slice(0, 60),
  }))()`)
  console.log('  · 答疑评议状态：', JSON.stringify(qaState))
  await evaluate(`(() => { document.documentElement.style.scrollBehavior = 'auto'; const el = document.querySelector('.result-area'); if (el) { window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 72); } return window.scrollY; })()`)
  await sleep(900)
  await screenshot(`${PREFIX}-assistant-qa-result.png`)
  reportPageErrors('AI 助教 · 答疑评议')

  await navigate(`${BASE}/assistant?tab=plan`)
  await waitFor(`!!document.querySelector('.plan-fields')`, '学习计划表单', 10000)
  await sleep(300)
  await evaluate(`document.querySelector('.ask-btn')?.click()`)
  await waitFor(`!!document.querySelector('.plan-result .day-card')`, '学习计划完成', 30000)
  await sleep(700)
  await screenshot(`${PREFIX}-assistant-plan.png`)
  if (full) await screenshot(`${PREFIX}-assistant-plan-full.png`, true)
  const planState = await evaluate(`(() => ({
    verdict: [document.querySelector('.plan-head h2')?.textContent?.trim() || '', document.querySelector('.plan-badge')?.textContent?.trim() || ''].filter(Boolean).join(' · '),
    days: document.querySelectorAll('.day-card').length,
    agents: document.querySelectorAll('.crew-card').length,
    selfTests: document.querySelectorAll('.day-test').length,
  }))()`)
  console.log('  · 学习计划状态：', JSON.stringify(planState))
  await evaluate(`(() => { document.documentElement.style.scrollBehavior = 'auto'; const el = document.querySelector('.result-area'); if (el) { window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 72); } return window.scrollY; })()`)
  await sleep(900)
  await screenshot(`${PREFIX}-assistant-plan-result.png`)
  reportPageErrors('AI 助教 · 学习计划')

  if (pageErrors.length || consoleErrors.length) process.exitCode = 2
}

try {
  await main()
} catch (error) {
  console.error('\n截图失败：', error?.message || error)
  process.exitCode = 1
} finally {
  cleanup()
  await sleep(250)
  process.exit(process.exitCode || 0)
}
