/**
 * 展示层 OCR 文本清理（不改检索文本/索引/指标）。
 *
 * 真实课件里的示意图（如 0/1 网格）会被 OCR 拆成大量孤立的 "0" / "1" 行，
 * 直接铺在证据卡里很长、很丑。这里只做“给人看”的整理：
 * - 丢掉纯符号/纯数字行、单个/两个拉丁字符的碎片（L / T / xi / xN…）
 * - 丢掉重复行（不区分大小写）
 * - 保留有信息的文字，用空格拼成一段
 *
 * 原样文本仍保存在命中数据里（证据详情可查），不会被这个函数修改或删除。
 */
const CJK_RE = /[\u3400-\u9fff]/
const SYMBOL_ONLY_RE = /^[\s\d0OoIl|.,;:'"`~_\-–—=+*/\\()[\]{}<>%·•]+$/
const SHORT_LATIN_RE = /^[A-Za-z]{1,2}$/

export function tidyOcrText(raw: string | null | undefined): string {
  const lines = (raw ?? '')
    .split(/\r?\n/)
    .map((line) => line.replace(/\s+/g, ' ').trim())
    .filter(Boolean)

  const seen = new Set<string>()
  const kept: string[] = []

  for (const line of lines) {
    const compact = line.replace(/\s+/g, '')
    if (!compact) continue
    if (SYMBOL_ONLY_RE.test(compact)) continue
    if (!CJK_RE.test(compact) && compact.length <= 2) continue
    if (SHORT_LATIN_RE.test(compact)) continue

    const hasLetterOrCjk = /[A-Za-z\u3400-\u9fff]/.test(compact)
    const digitRatio = [...compact].filter((ch) => /\d/.test(ch)).length / compact.length
    if (!hasLetterOrCjk && digitRatio > 0.5) continue

    const key = compact.toLowerCase()
    if (seen.has(key)) continue
    seen.add(key)
    kept.push(line)
  }

  return kept.join(' ').replace(/\s+/g, ' ').trim()
}
