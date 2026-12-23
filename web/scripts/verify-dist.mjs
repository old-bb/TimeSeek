#!/usr/bin/env node
/**
 * 交付前自检（仅开发用）：
 *  - web/dist/index.html、assets/*.js|css、favicon.svg 存在；
 *  - 生产 bundle 不含 mock 服务 / mock 样例数据 / mock 角标痕迹；
 *  - 不引用外部字体、CDN 脚本或外链样式（离线可用）。
 *
 * 用法：npm run verify:dist   （或 node scripts/verify-dist.mjs）
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const WEB_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const DIST = path.join(WEB_DIR, 'dist')

function walk(dir) {
  const out = []
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) out.push(...walk(full))
    else out.push(full)
  }
  return out
}

let failures = 0
function check(name, condition, detail = '') {
  if (condition) {
    console.log(`  ✓ ${name}${detail ? ` — ${detail}` : ''}`)
  } else {
    failures += 1
    console.log(`  ✗ ${name}${detail ? ` — ${detail}` : ''}`)
  }
}

console.log('\nTimeSeek 前端 dist 自检')
if (!fs.existsSync(DIST)) {
  console.error('dist 不存在，请先运行 npm run build。')
  process.exit(1)
}
const files = walk(DIST)
const rels = files.map((file) => path.relative(DIST, file).replace(/\\/g, '/'))
const htmlPath = path.join(DIST, 'index.html')
const jsFiles = files.filter((file) => file.endsWith('.js'))
const cssFiles = files.filter((file) => file.endsWith('.css'))

check('dist/index.html 存在', fs.existsSync(htmlPath))
check('dist/favicon.svg 存在', fs.existsSync(path.join(DIST, 'favicon.svg')))
check('存在 JS 与 CSS 产物', jsFiles.length >= 1 && cssFiles.length >= 1, `${jsFiles.length} js / ${cssFiles.length} css`)
check('入口只引用相对根路径 /assets 与 /favicon.svg（base: /）', (() => {
  const html = fs.readFileSync(htmlPath, 'utf8')
  return /src="\/assets\/index-[^"]+\.js"/.test(html) && /href="\/assets\/index-[^"]+\.css"/.test(html) && html.includes('href="/favicon.svg"')
})())

const textFiles = files.filter((file) => /\.(html|js|css|svg|json)$/i.test(file))
const contents = textFiles.map((file) => ({ file: path.relative(DIST, file).replace(/\\/g, '/'), text: fs.readFileSync(file, 'utf8') }))
const mockMarkers = [
  'dev-mock-server',
  'MOCK 演示数据',
  'ts-mock-ribbon',
  'mock-run-',
  'mock-eval-',
  'MOCK_THRESHOLDS',
  'QUESTION_BANK',
  'dev-mock',
]
const mockHits = []
for (const { file, text } of contents) {
  for (const marker of mockMarkers) {
    if (text.includes(marker)) mockHits.push(`${file}: ${marker}`)
  }
}
check('生产产物不含 mock 服务 / mock 样例 / mock 角标痕迹', mockHits.length === 0, mockHits.slice(0, 4).join(' | '))

const externalMarkers = ['fonts.googleapis', 'fonts.gstatic', 'unpkg.com', 'cdn.jsdelivr.net', 'cdnjs.cloudflare.com', 'cdn.bootcdn.net']
const externalHits = []
for (const { file, text } of contents) {
  for (const marker of externalMarkers) {
    if (text.includes(marker)) externalHits.push(`${file}: ${marker}`)
  }
}
check('无外部字体 / CDN 脚本 / 外链样式引用（离线运行）', externalHits.length === 0, externalHits.slice(0, 4).join(' | '))
check('index.html 不引用外部 http(s) 资源', !/https?:\/\//i.test(fs.readFileSync(htmlPath, 'utf8')))

const totalBytes = files.reduce((sum, file) => sum + fs.statSync(file).size, 0)
console.log(`\n产物文件（${rels.length} 个，共 ${(totalBytes / 1024).toFixed(1)} KB）：`)
for (const rel of rels.sort()) console.log(`  - ${rel} (${(fs.statSync(path.join(DIST, rel)).size / 1024).toFixed(1)} KB)`)

if (failures > 0) {
  console.error(`\n自检失败：${failures} 项`)
  process.exit(1)
}
console.log('\n自检通过：dist 可直接由 FastAPI 托管，不含 mock 数据。')
