/**
 * 展示层格式化工具。内部数据始终是整数毫秒，只在这里转成人类可读文本。
 */

const pad2 = (value: number): string => String(Math.max(0, Math.floor(value))).padStart(2, '0')

function safeMs(ms: number | null | undefined): number | null {
  if (ms === null || ms === undefined) return null
  const value = Number(ms)
  if (!Number.isFinite(value)) return null
  return Math.max(0, value)
}

/** 00:46 / 12:30，超过一小时显示 1:02:03。用于时长、区间与已用时间。 */
export function fmtTime(ms: number | null | undefined): string {
  const value = safeMs(ms)
  if (value === null) return '—'
  const totalSeconds = Math.floor(value / 1000)
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60
  return hours > 0 ? `${hours}:${pad2(minutes)}:${pad2(seconds)}` : `${pad2(minutes)}:${pad2(seconds)}`
}

/** 00:46.0，用于证据锚点 / seek / 定位反馈（保留 0.1 秒）。 */
export function fmtTimePrecise(ms: number | null | undefined): string {
  const value = safeMs(ms)
  if (value === null) return '—'
  const tenths = Math.floor(value / 100) % 10
  return `${fmtTime(Math.floor(value / 1000) * 1000)}.${tenths}`
}

/** 比例（0–1）→ 百分比，空值显示 —。 */
export function fmtPercent(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined) return '—'
  const num = Number(value)
  if (!Number.isFinite(num)) return '—'
  return `${(num * 100).toFixed(digits)}%`
}

/** 相似度 / 阈值：保留三位小数；null → —。 */
export function fmtScore(value: number | null | undefined, digits = 3): string {
  if (value === null || value === undefined) return '—'
  const num = Number(value)
  if (!Number.isFinite(num)) return '—'
  return num.toFixed(digits)
}

/** 毫秒指标：整数不带小数，非整数保留一位；带千分位。 */
export function fmtMs(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined) return '—'
  const num = Number(value)
  if (!Number.isFinite(num)) return '—'
  const factor = 10 ** digits
  const rounded = Math.round(num * factor) / factor
  const isInt = Math.abs(rounded - Math.round(rounded)) < 1e-9
  const text = isInt
    ? Math.round(rounded).toLocaleString('en-US')
    : rounded.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
  return `${text} ms`
}

/** ISO 时间 → 本地 2026-12-22 23:15。解析失败时原样返回。 */
export function fmtDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return iso
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())} ${pad2(date.getHours())}:${pad2(date.getMinutes())}`
}

export function fmtBytes(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined || !Number.isFinite(bytes)) return '—'
  if (bytes < 1024) return `${Math.round(bytes)} B`
  const units = ['KB', 'MB', 'GB', 'TB']
  let value = bytes / 1024
  let index = 0
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024
    index += 1
  }
  return `${value >= 100 ? value.toFixed(0) : value.toFixed(1)} ${units[index]}`
}

/** 封面占位的首字符（中文取首字，英文转大写）。 */
export function firstChar(name: string | null | undefined): string {
  const text = (name ?? '').trim()
  const chars = Array.from(text)
  return (chars[0] ?? 'T').toUpperCase()
}

export function stripExtension(name: string): string {
  return name.replace(/\.[a-z0-9]{1,8}$/i, '') || name
}

/** 把任意值限制在 0–1，用于 CSS 条宽。 */
export function clamp01(value: number | null | undefined): number {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return 0
  return Math.min(1, Math.max(0, Number(value)))
}

/** 从若干候选值里取第一个有限数字（阈值等可选扩展字段的容错解析）。 */
export function firstFiniteNumber(...values: unknown[]): number | null {
  for (const value of values) {
    if (typeof value === 'number' && Number.isFinite(value)) return value
    if (typeof value === 'string' && value.trim() !== '' && Number.isFinite(Number(value))) {
      return Number(value)
    }
  }
  return null
}

/** 将未知对象渲染成一行紧凑文本（实验配置 / calibration / 其它扩展字段）。 */
export function compactValue(value: unknown, maxLength = 120): string {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'string') return truncate(value, maxLength)
  if (typeof value === 'number') return Number.isInteger(value) ? String(value) : String(Math.round(value * 1000) / 1000)
  if (typeof value === 'boolean') return value ? '是' : '否'
  if (Array.isArray(value)) {
    const text = value.map((item) => compactValue(item, maxLength)).join(' / ')
    return truncate(text, maxLength)
  }
  if (typeof value === 'object') {
    try {
      return truncate(JSON.stringify(value), maxLength)
    } catch {
      return '[对象]'
    }
  }
  return truncate(String(value), maxLength)
}

export function truncate(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text
  return `${text.slice(0, Math.max(0, maxLength - 1))}…`
}

/** 读取对象里的非空字符串（用于可选 message 字段）。 */
export function pickText(...values: unknown[]): string {
  for (const value of values) {
    if (typeof value === 'string' && value.trim() !== '') return value.trim()
  }
  return ''
}
