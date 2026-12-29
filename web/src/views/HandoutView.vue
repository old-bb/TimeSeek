<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { errorInfo, getHandout, handoutDownloadUrl } from '../api'
import type { Handout, HandoutChapter, HandoutSelfTest } from '../types'
import Icon from '../components/Icon.vue'
import { fmtTime } from '../utils/format'

/**
 * 配套讲义：把长视频读成一本书。
 * 所有正文都来自后端抽取的课件原文（OCR）与老师原话（ASR），本页只做书页排版：
 * 去重、加合适的标点、合并成可读段落；不添加、不改写任何内容。
 */
const props = defineProps<{ id: string }>()
const route = useRoute()
const handout = ref<Handout | null>(null)
const loading = ref(true)
const error = ref<{ title: string; message: string } | null>(null)
let controller: AbortController | null = null

const videoId = computed(() => String(route.params.id || props.id || ''))
const watchLink = computed(() => `/watch/${encodeURIComponent(videoId.value)}`)

function norm(s: string): string {
  return s.replace(/\s+/g, '').replace(/[，,。.；;：:、!?！？「」“”"'()（）]/g, '').toLowerCase()
}

/** 中文与英文/数字之间留一点空，纯粹是排版，不改词句。 */
function typeset(s: string): string {
  return s
    .replace(/([\u4e00-\u9fff])([A-Za-z0-9])/g, '$1 $2')
    .replace(/([A-Za-z0-9])([\u4e00-\u9fff])/g, '$1 $2')
    .replace(/ {2,}/g, ' ')
}

/** 只取原文里“有内容”的行：去掉重复的页标题、纯装饰/制作说明与重复片段；不改写词句。 */
function cleanBoardLines(ch: HandoutChapter): string[] {
  const titleKey = norm(ch.title)
  const keep: string[] = []
  for (const raw of ch.ocr_lines) {
    let line = raw
      .replace(/\s+/g, ' ')
      .trim()
      .replace(/^[•·▪‣\-–—*]\s*/, '')
      .replace(/^[，,。.；;：:\s]+/, '')
      .replace(/[，,；;：:]+$/, '')
    line = typeset(line)
    if (!line) continue
    if (/^(自制课件|合成语音|非真实课堂|仅供|本页)/.test(line)) continue
    const k = norm(line)
    if (!k || k === titleKey) continue
    if (keep.some((x) => norm(x) === k)) continue
    if (keep.some((x) => norm(x).includes(k) && k.length >= 3)) continue
    const sup = keep.findIndex((x) => k.includes(norm(x)) && norm(x).length >= 3)
    if (sup >= 0) {
      keep[sup] = line
    } else {
      keep.push(line)
    }
  }
  return keep
}

/** 把课件上的短句连成一段可读的原文；只补句号/去重，不增加任何内容。 */
function boardProse(ch: HandoutChapter): string {
  const lines = cleanBoardLines(ch)
  if (!lines.length) return ''
  return lines
    .map((line) => line.replace(/[，,；;：:]+$/, ''))
    .join('。')
    .replace(/。+/g, '。') + '。'
}

function fmtStart(ms: number): string {
  return fmtTime(ms)
}

async function load(): Promise<void> {
  controller?.abort()
  controller = new AbortController()
  loading.value = true
  error.value = null
  try {
    handout.value = await getHandout(videoId.value, controller.signal)
  } catch (err) {
    if ((err as { name?: string })?.name === 'AbortError') return
    const info = errorInfo(err)
    error.value = {
      title: info.status === 404 ? '找不到这段视频' : info.code === 'NETWORK_ERROR' ? '连不上服务' : '讲义暂时打不开',
      message: info.status === 404 ? '它可能已被删除，回视频库看看别的吧。' : info.message,
    }
    handout.value = null
  } finally {
    loading.value = false
  }
  if (handout.value && route.hash) {
    await nextTick()
    scrollToHash()
  }
}

function scrollToId(id: string): void {
  const target = document.getElementById(id)
  if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

/** 从计划/助教带 #chN 或 #selftest 打开时，等书页渲染后再滚到目标。 */
function scrollToHash(): void {
  const raw = route.hash.replace(/^#/, '')
  if (raw) scrollToId(decodeURIComponent(raw))
}

/** 目录和顶部“课后自测”在书内跳转；不交给原生 anchor，避免路由把滚动重置回顶部。 */
function jumpTo(id: string): void {
  if (window.location.hash !== `#${id}`) {
    window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}#${id}`)
  }
  scrollToId(id)
}

function printBook(): void {
  window.print()
}
function watchAt(ms: number, extra = ''): string {
  return `/watch/${encodeURIComponent(videoId.value)}?t=${Math.max(0, Math.round(ms))}&from=handout${extra}`
}
function chapterLink(ch: HandoutChapter): string {
  return watchAt(ch.start_ms)
}
function hintStartMs(q: HandoutSelfTest): number | null {
  const m = q.time_hints[0]?.match(/(\d+):(\d{2})/)
  return m ? (Number(m[1]) * 60 + Number(m[2])) * 1000 : null
}
function searchLink(query: string, startMs: number | null = null): string {
  const extra = `&q=${encodeURIComponent(query)}&mode=fusion`
  return startMs === null
    ? `/watch/${encodeURIComponent(videoId.value)}?${extra.slice(1)}`
    : watchAt(startMs, extra)
}

watch(() => route.params.id, () => load())
watch(() => route.hash, () => {
  if (handout.value) void nextTick(scrollToHash)
})
onMounted(load)
</script>

<template>
  <main class="handout-page">
    <div class="book-wrap">
      <div class="book-toolbar no-print">
        <router-link :to="watchLink" class="toolbar-back">
          <Icon name="arrow-left" :size="15" />
          回到视频
        </router-link>
        <div v-if="handout" class="toolbar-actions">
          <a v-if="handout.self_test.length" class="save-link" href="#selftest" @click.prevent="jumpTo('selftest')">课后自测</a>
          <a class="save-link" :href="handoutDownloadUrl(videoId, 'html')" download>保存 HTML</a>
          <a class="save-link" :href="handoutDownloadUrl(videoId, 'docx')" download>Word</a>
          <a class="save-link" :href="handoutDownloadUrl(videoId, 'md')" download>Markdown</a>
          <button type="button" class="save-link is-print" @click="printBook">打印 / 存为 PDF</button>
        </div>
      </div>

      <div v-if="loading" class="book-state" aria-busy="true">
        <span class="spinner" aria-hidden="true"></span>
        正在翻开这段视频…
      </div>

      <div v-else-if="error" class="book-state is-error">
        <h1>{{ error.title }}</h1>
        <p>{{ error.message }}</p>
        <div class="state-actions">
          <button type="button" class="btn btn-primary btn-sm" @click="load">再试一次</button>
          <router-link :to="watchLink" class="btn btn-secondary btn-sm">回到视频</router-link>
          <router-link to="/" class="btn btn-ghost btn-sm">去视频库</router-link>
        </div>
      </div>

      <template v-else-if="handout">
        <div class="book-sheet">
          <!-- 封面 -->
          <header class="book-cover">
            <p class="cover-imprint">TimeSeek 课堂讲义</p>
            <div class="cover-rule" aria-hidden="true"><span></span></div>
            <h1 class="cover-title">{{ handout.video.name }}</h1>
            <p class="cover-kind">配套讲义</p>
            <p class="cover-sub">据课堂原声与课件画面整理</p>
            <div class="cover-bottom">
              <span>{{ fmtTime(handout.video.duration_ms) }}</span>
              <span class="cover-dot" aria-hidden="true">·</span>
              <span>{{ handout.chapters.length }} 章</span>
              <span class="cover-dot" aria-hidden="true">·</span>
              <span>{{ handout.generated_label }}</span>
            </div>
          </header>

          <!-- 目录 -->
          <section id="contents" class="contents book-toc">
            <h2>目录</h2>
            <ol class="toc-list">
              <li v-for="item in handout.toc" :key="item.index">
                <a :href="`#ch${item.index}`" class="toc-link" @click.prevent="jumpTo(`ch${item.index}`)">
                  <span class="toc-no">{{ String(item.index).padStart(2, '0') }}</span>
                  <span class="toc-name">{{ typeset(item.title) }}</span>
                  <span class="toc-dots" aria-hidden="true"></span>
                  <span class="toc-page">{{ item.time_range.split('–')[0] }}</span>
                </a>
              </li>
              <li v-if="handout.self_test.length">
                <a href="#selftest" class="toc-link" @click.prevent="jumpTo('selftest')">
                  <span class="toc-no">附</span>
                  <span class="toc-name">课后自测</span>
                  <span class="toc-dots" aria-hidden="true"></span>
                  <span class="toc-page">{{ handout.self_test.length }} 题</span>
                </a>
              </li>
            </ol>
          </section>

          <!-- 正文 -->
          <article v-for="ch in handout.chapters" :id="`ch${ch.index}`" :key="ch.index" class="book-chapter">
            <header class="chapter-head">
              <span class="chapter-kicker">第 {{ ch.index }} 章</span>
              <h2>{{ typeset(ch.title) }}</h2>
              <p class="chapter-time">{{ ch.time_range }}</p>
            </header>

            <figure v-if="ch.image_url" class="chapter-figure">
              <img :src="ch.image_url" :alt="`第 ${ch.page} 页课件`" loading="lazy" />
              <figcaption>课件原页 · {{ ch.time_range }}</figcaption>
            </figure>

            <section v-if="boardProse(ch)" class="book-section">
              <h3>课件上写着</h3>
              <p class="board-prose">{{ boardProse(ch) }}</p>
            </section>

            <section v-if="ch.asr.length" class="book-section">
              <h3>老师讲</h3>
              <p class="teacher-speech">
                <template v-for="(q, qi) in ch.asr" :key="q.unit_id">
                  <span class="speech-time">{{ fmtStart(q.start_ms) }}</span>{{ typeset(q.text) }}<template v-if="qi < ch.asr.length - 1"> </template>
                </template>
              </p>
            </section>
            <p v-else-if="ch.session_note" class="quiet-note">{{ ch.session_note }}</p>

            <footer class="chapter-end">
              <router-link :to="chapterLink(ch)" class="chapter-back">回到这段原片 <span aria-hidden="true">→</span></router-link>
            </footer>
          </article>

          <article v-if="handout.loose_asr.length" id="loose" class="book-chapter">
            <header class="chapter-head">
              <span class="chapter-kicker">附录</span>
              <h2>课前与课后的几句话</h2>
              <p class="chapter-time">未能归入某一页课件的口播</p>
            </header>
            <p class="teacher-speech">
              <template v-for="(q, qi) in handout.loose_asr" :key="q.unit_id">
                <span class="speech-time">{{ fmtStart(q.start_ms) }}</span>{{ typeset(q.text) }}<template v-if="qi < handout.loose_asr.length - 1"> </template>
              </template>
            </p>
          </article>

          <!-- 课后自测 -->
          <section v-if="handout.self_test.length" id="selftest" class="book-appendix selftest">
            <h2>课后自测</h2>
            <p class="appendix-lead">合上讲义，试着回答下面的问题；想不起来时，再回原片核对。</p>
            <ol class="quiz-list">
              <li v-for="q in handout.self_test" :key="`${q.id}-${q.query}`" class="quiz-item">
                <span class="quiz-q">{{ q.query }}</span>
                <router-link :to="searchLink(q.query, hintStartMs(q))" class="quiz-link">
                  <span class="quiz-hint">{{ q.time_hints.join(' / ') || '回看原片' }}</span>
                  <span>去看看 →</span>
                </router-link>
              </li>
            </ol>
          </section>

          <!-- 版权/说明 -->
          <section class="book-appendix colophon">
            <h2>关于这本讲义</h2>
            <p>这本讲义根据这段视频的<strong>课堂原声</strong>与<strong>课件画面</strong>整理，只摘取原文，没有改写或补充。语音和画面识别可能有误差，遇到不一致时请以原片为准。</p>
            <p class="colophon-foot">TimeSeek 知识时光机 · 整理于 {{ handout.generated_label }}</p>
            <details class="imprint-more">
              <summary>整理信息</summary>
              <dl>
                <dt>视频</dt><dd>{{ handout.video.id }}</dd>
                <dt>索引版本</dt><dd>{{ handout.video.rev }} · {{ handout.video.config_hash }}</dd>
                <dt>原片时长</dt><dd>{{ fmtTime(handout.video.duration_ms) }}</dd>
                <dt>整理方式</dt><dd>按课件页分章，保留老师原话与课件原文；展示层只去除纯页码与 0/1 噪声</dd>
              </dl>
            </details>
          </section>
        </div>
      </template>
    </div>
  </main>
</template>

<style scoped>
.handout-page {
  padding: 18px 20px 64px;
  background:
    radial-gradient(1100px 460px at 50% -160px, rgba(255, 253, 248, 0.8), transparent 70%),
    var(--bg);
}
.book-wrap { max-width: 980px; margin: 0 auto; }
.book-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding: 4px 6px 12px; }
.toolbar-back { display: inline-flex; align-items: center; gap: 5px; color: var(--muted); font-size: 13px; }
.toolbar-back:hover { color: var(--primary); }
.toolbar-actions { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.save-link { border: none; background: none; padding: 5px 10px; border-radius: 999px; color: var(--muted); font-size: 12.5px; cursor: pointer; text-decoration: none; transition: background 0.15s ease, color 0.15s ease; }
.save-link:hover { background: rgba(181, 69, 44, 0.08); color: var(--primary-strong); }
.save-link.is-print { font-family: inherit; }
.save-link + .save-link { position: relative; }
.save-link + .save-link::before { content: '·'; position: absolute; left: -1px; color: var(--border-strong); pointer-events: none; }

.book-state { display: flex; align-items: center; justify-content: center; gap: 10px; min-height: 300px; color: var(--muted); font-size: 14px; }
.book-state.is-error { flex-direction: column; text-align: center; }
.book-state.is-error h1 { font-family: var(--font-display); font-size: 26px; color: var(--ink); }
.state-actions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; margin-top: 8px; }

/* The book itself: one continuous sheet with generous margins and book typography. */
.book-sheet {
  max-width: 860px;
  margin: 0 auto;
  padding: 0 72px 58px;
  background: #fbf8f1;
  border: 1px solid rgba(214, 202, 180, 0.65);
  box-shadow: 0 30px 70px -48px rgba(60, 43, 24, 0.38), 0 2px 4px rgba(60, 43, 24, 0.04);
  color: var(--ink);
  font-family: "Noto Serif SC", "Songti SC", "STSong", "SimSun", serif;
  font-size: 16.5px;
  line-height: 1.95;
}

/* cover */
.book-cover { padding: 92px 0 70px; text-align: center; border-bottom: 1px solid var(--border); }
.cover-imprint { font-family: var(--font-sans); font-size: 11px; letter-spacing: 0.28em; color: var(--primary); font-weight: 600; }
.cover-rule { display: flex; align-items: center; gap: 10px; justify-content: center; margin: 18px auto 24px; color: var(--primary); }
.cover-rule span { display: block; width: 38px; height: 1px; background: var(--border-strong); }
.cover-rule::before, .cover-rule::after { content: ''; display: block; width: 4px; height: 4px; background: var(--primary); transform: rotate(45deg); opacity: 0.75; }
.cover-title { font-family: var(--font-display); font-size: clamp(31px, 4.6vw, 47px); line-height: 1.32; color: var(--ink); max-width: 690px; margin: 0 auto; letter-spacing: -0.01em; text-wrap: balance; }
.cover-kind { font-family: var(--font-display); font-size: clamp(24px, 3vw, 32px); color: var(--primary); margin-top: 8px; letter-spacing: 0.14em; }
.cover-sub { font-family: var(--font-sans); font-size: 13px; color: var(--muted); margin-top: 18px; letter-spacing: 0.03em; }
.cover-bottom { display: flex; align-items: center; justify-content: center; gap: 10px; flex-wrap: wrap; margin-top: 44px; font-family: var(--font-sans); font-size: 11.5px; color: var(--muted-2); letter-spacing: 0.06em; }
.cover-dot { color: var(--border-strong); }

/* contents */
.contents { padding: 50px 0 40px; border-bottom: 1px solid var(--border); scroll-margin-top: 86px; }
.contents h2, .book-appendix h2 { font-family: var(--font-display); font-size: clamp(26px, 3.2vw, 34px); line-height: 1.3; margin: 4px 0 22px; letter-spacing: 0.04em; }
.toc-list { display: flex; flex-direction: column; gap: 3px; }
.toc-link { display: flex; align-items: baseline; gap: 14px; padding: 8px 2px; color: var(--ink-2); font-size: 15px; text-decoration: none; }
.toc-link:hover { color: var(--primary); }
.toc-no { font-family: var(--font-serif-num); font-size: 12px; color: var(--primary); width: 24px; flex: none; }
.toc-name { flex: none; max-width: 78%; }
.toc-dots { flex: 1; border-bottom: 1px dotted var(--border-strong); transform: translateY(-4px); min-width: 16px; }
.toc-page { font-family: var(--font-serif-num); font-size: 12px; color: var(--muted); flex: none; }

/* chapters */
.book-chapter { padding: 62px 0 40px; border-bottom: 1px solid var(--border); scroll-margin-top: 86px; }
.chapter-head { text-align: center; margin-bottom: 30px; }
.chapter-kicker { font-family: var(--font-sans); font-size: 11px; letter-spacing: 0.24em; color: var(--primary); font-weight: 600; }
.chapter-head h2 { font-family: var(--font-display); font-size: clamp(27px, 3.4vw, 37px); line-height: 1.38; margin: 8px 0 6px; overflow-wrap: anywhere; text-wrap: balance; }
.chapter-time { font-family: var(--font-serif-num); color: var(--muted); font-size: 12.5px; letter-spacing: 0.06em; }
.chapter-figure { margin: 0 0 30px; }
.chapter-figure img { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain; border: 1px solid rgba(201, 191, 171, 0.7); background: #fff; }
.chapter-figure figcaption { margin-top: 9px; text-align: center; font-family: var(--font-sans); font-size: 11.5px; color: var(--muted-2); letter-spacing: 0.04em; }
.book-section { margin: 26px 0 0; }
.book-section h3 { display: flex; align-items: center; gap: 10px; font-family: var(--font-sans); font-size: 12px; font-weight: 700; letter-spacing: 0.16em; color: var(--primary); margin-bottom: 8px; }
.book-section h3::after { content: ''; flex: 1; height: 1px; background: var(--border); }
.board-prose { color: var(--ink); font-size: 16.5px; line-height: 2; text-align: justify; margin: 0; }
.teacher-speech { margin: 0; font-size: 16.5px; line-height: 2.05; color: var(--ink); text-align: justify; }
.speech-time { font-family: var(--font-serif-num); font-size: 11px; color: var(--primary); vertical-align: super; margin-right: 5px; letter-spacing: 0; }
.speech-time + .speech-time { margin-left: 0; }
.teacher-speech :deep(br) { display: none; }
.quiet-note { color: var(--muted); font-size: 14px; font-style: italic; }
.chapter-end { display: flex; justify-content: flex-end; margin-top: 26px; }
.chapter-back { font-family: var(--font-sans); font-size: 12px; color: var(--muted); text-decoration: none; border-bottom: 1px solid transparent; padding-bottom: 1px; }
.chapter-back:hover { color: var(--primary); border-color: var(--primary-border); }

/* appendices */
.book-appendix { padding: 54px 0 34px; border-bottom: 1px solid var(--border); scroll-margin-top: 86px; }
.book-appendix h2 { margin-bottom: 10px; }
.appendix-lead { color: var(--muted); font-size: 14px; margin-bottom: 14px; }
.quiz-list { counter-reset: quiz; list-style: none; margin: 0; padding: 0; }
.quiz-item { counter-increment: quiz; display: flex; align-items: baseline; gap: 12px; padding: 12px 0; border-bottom: 1px solid rgba(225, 217, 200, 0.75); font-size: 15.5px; }
.quiz-item::before { content: counter(quiz, decimal-leading-zero); font-family: var(--font-serif-num); font-size: 12px; color: var(--primary); flex: none; width: 24px; }
.quiz-q { flex: 1; line-height: 1.7; }
.quiz-link { display: flex; align-items: center; gap: 8px; flex: none; font-family: var(--font-sans); color: var(--primary); font-size: 12px; text-decoration: none; white-space: nowrap; }
.quiz-hint { font-family: var(--font-serif-num); color: var(--muted-2); font-size: 11px; }
.quiz-link:hover { color: var(--primary-strong); }

.colophon { border-bottom: none; padding-bottom: 8px; }
.colophon > p { font-size: 14px; line-height: 1.9; color: var(--ink-2); margin: 0 0 10px; max-width: 650px; }
.colophon strong { color: var(--ink); }
.colophon-foot { font-family: var(--font-sans); font-size: 11.5px !important; color: var(--muted-2) !important; margin-top: 22px !important; letter-spacing: 0.03em; }
.imprint-more { margin-top: 18px; font-family: var(--font-sans); font-size: 11.5px; color: var(--muted); }
.imprint-more summary { cursor: pointer; width: fit-content; padding: 2px 0; color: var(--muted-2); }
.imprint-more dl { display: grid; grid-template-columns: 78px minmax(0, 1fr); gap: 4px 12px; margin: 10px 0 0; font-size: 11px; }
.imprint-more dt { color: var(--muted-2); }
.imprint-more dd { margin: 0; overflow-wrap: anywhere; font-family: var(--font-mono); }

@media (max-width: 760px) {
  .handout-page { padding: 8px 8px 36px; }
  .book-toolbar { padding: 4px 5px 8px; }
  .book-sheet { padding: 0 22px 34px; font-size: 15.5px; }
  .book-cover { padding: 58px 0 46px; }
  .cover-title { font-size: 30px; }
  .cover-kind { font-size: 23px; }
  .contents { padding: 34px 0 28px; }
  .book-chapter { padding: 42px 0 26px; }
  .chapter-head h2 { font-size: 26px; }
  .board-prose, .teacher-speech { font-size: 15.5px; line-height: 1.95; text-align: left; }
  .toc-name { max-width: 62%; }
  .quiz-item { flex-wrap: wrap; gap: 6px 10px; }
  .quiz-link { margin-left: 36px; }
  .cover-bottom { gap: 6px; }
}

@media print {
  :global(.topbar), :global(.app-footer), :global(.skip-link) { display: none !important; }
  :global(.app-main) { padding: 0 !important; }
  .no-print { display: none !important; }
  .handout-page { padding: 0; background: #fff; }
  .book-wrap { max-width: none; }
  .book-sheet { max-width: none; margin: 0; padding: 0 12mm 12mm; border: none; box-shadow: none; background: #fff; font-size: 11pt; }
  .book-cover { min-height: 92vh; padding: 32mm 0 12mm; display: flex; flex-direction: column; justify-content: center; page-break-after: always; }
  .contents { page-break-after: always; }
  .book-chapter, .book-appendix { break-before: page; page-break-before: always; border-bottom: none; }
  .book-chapter:first-of-type { page-break-before: auto; }
  .chapter-figure, .book-section, .quiz-item { break-inside: avoid; }
  .chapter-figure img { max-height: 95mm; object-fit: contain; }
  .colophon { border-bottom: none; }
  .cover-rule span { background: #bbb; }
}
</style>
