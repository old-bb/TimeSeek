<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { errorInfo, getHandout, handoutDownloadUrl } from '../api'
import type { Handout } from '../types'
import Icon from '../components/Icon.vue'
import { fmtTime } from '../utils/format'

/**
 * 配套讲义（把长视频变成一本书）：
 * 内容全部来自后端 HandoutService 对 ASR 原话 + OCR 课件原文的确定性抽取，
 * 本页只负责“书”的阅读、下载与打印体验。
 */
const props = defineProps<{ id: string }>()
const route = useRoute()
const handout = ref<Handout | null>(null)
const loading = ref(true)
const error = ref<{ title: string; message: string } | null>(null)
let controller: AbortController | null = null

const videoId = computed(() => String(route.params.id || props.id || ''))
const watchLink = computed(() => `/watch/${encodeURIComponent(videoId.value)}`)

function fmtAsrTime(ms: number): string {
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
      title: info.status === 404 ? '视频不存在' : info.code === 'NETWORK_ERROR' ? '无法连接后端服务' : '讲义暂时无法生成',
      message: info.message,
    }
    handout.value = null
  } finally {
    loading.value = false
  }
}

function printBook(): void {
  window.print()
}

function searchLink(query: string): string {
  return `/watch/${encodeURIComponent(videoId.value)}?q=${encodeURIComponent(query)}&mode=fusion`
}

watch(() => route.params.id, () => load())
onMounted(load)
</script>

<template>
  <main class="handout-page">
    <div class="book-wrap">
      <div class="book-toolbar no-print">
        <router-link :to="watchLink" class="toolbar-back">
          <Icon name="arrow-left" :size="16" />
          返回工作台
        </router-link>
        <div v-if="handout" class="toolbar-actions">
          <span class="toolbar-note">下载讲义</span>
          <a class="btn btn-primary btn-sm" :href="handoutDownloadUrl(videoId, 'html')" download>
            HTML <span class="btn-tip">可打印 PDF</span>
          </a>
          <a class="btn btn-secondary btn-sm" :href="handoutDownloadUrl(videoId, 'docx')" download>Word</a>
          <a class="btn btn-secondary btn-sm" :href="handoutDownloadUrl(videoId, 'md')" download>Markdown</a>
          <button type="button" class="btn btn-ghost btn-sm" @click="printBook">
            <Icon name="terminal" :size="14" />
            打印 / 存为 PDF
          </button>
        </div>
      </div>

      <div v-if="loading" class="book-state" aria-busy="true">
        <span class="spinner" aria-hidden="true"></span>
        正在把视频编排成一本配套讲义…
      </div>

      <div v-else-if="error" class="book-state is-error">
        <h1>{{ error.title }}</h1>
        <p>{{ error.message }}</p>
        <div class="state-actions">
          <button type="button" class="btn btn-primary btn-sm" @click="load">重试</button>
          <router-link :to="watchLink" class="btn btn-secondary btn-sm">回工作台</router-link>
          <router-link to="/" class="btn btn-ghost btn-sm">回视频库</router-link>
        </div>
      </div>

      <template v-else-if="handout">
        <header class="book-cover">
          <p class="cover-kicker">{{ handout.kicker }}</p>
          <h1 class="cover-title">{{ handout.title }}</h1>
          <p class="cover-sub">{{ handout.subtitle }}</p>
          <div class="cover-rule"></div>
          <div class="cover-meta">
            <span>{{ handout.video.name }}</span>
            <span>{{ fmtTime(handout.video.duration_ms) }}</span>
            <span>{{ handout.meta.n_pages }} 页课件</span>
            <span>{{ handout.meta.n_asr }} 条老师原话</span>
            <span>生成于 {{ handout.generated_label }}</span>
          </div>
          <div class="cover-chips">
            <span class="cover-chip"><Icon name="shield-check" :size="13" />严格抽取 · 不生成</span>
            <span class="cover-chip"><Icon name="captions" :size="13" />老师原话 + 课件原文</span>
            <span class="cover-chip"><Icon name="list" :size="13" />HTML / Word / Markdown 可下载</span>
          </div>
          <p class="cover-disclaimer">{{ handout.disclaimer }}</p>
          <div class="cover-stats">
            <div><b>{{ handout.chapters.length }}</b><span>章 · 按课件页编排</span></div>
            <div><b>{{ handout.meta.n_asr }}</b><span>条 · 带时间戳原话</span></div>
            <div><b>{{ handout.self_test.length }}</b><span>道 · 配套自测（来自题库）</span></div>
          </div>
        </header>

        <div class="book-layout">
          <aside class="book-toc no-print" aria-label="讲义目录">
            <p class="toc-title">目录</p>
            <nav>
              <a
                v-for="item in handout.toc"
                :key="item.index"
                :href="`#ch${item.index}`"
                class="toc-link"
              >
                <span class="toc-no">{{ String(item.index).padStart(2, '0') }}</span>
                <span class="toc-text">{{ item.title }}</span>
                <em>{{ item.time_range }}</em>
              </a>
              <a v-if="handout.self_test.length" href="#selftest" class="toc-link">
                <span class="toc-no">附</span>
                <span class="toc-text">配套自测</span>
                <em>{{ handout.self_test.length }} 题</em>
              </a>
            </nav>
            <p class="toc-foot">“把长视频，变成一本可以回看的书。”</p>
          </aside>

          <div class="book-main">
            <article v-for="ch in handout.chapters" :id="`ch${ch.index}`" :key="ch.index" class="book-chapter">
              <div class="chapter-top">
                <span class="chapter-no">第 {{ ch.index }} 章</span>
                <span class="chapter-time">{{ ch.time_range }} · 第 {{ ch.page }} 页</span>
              </div>
              <h2>{{ ch.title }}</h2>
              <figure v-if="ch.image_url" class="chapter-figure">
                <img :src="ch.image_url" :alt="`第 ${ch.page} 页课件关键帧`" loading="lazy" />
                <figcaption>课件关键帧 · {{ ch.time_range }} · 点击下方回工作台看原片</figcaption>
              </figure>
              <section class="book-block">
                <h3>课件原文 <small>OCR · 幻灯片上写了什么</small></h3>
                <div v-if="ch.ocr_lines.length" class="ocr-lines">
                  <p v-for="(line, i) in ch.ocr_lines" :key="i">{{ line }}</p>
                </div>
                <p v-else class="block-empty">（本页未识别到课件文字）</p>
              </section>
              <section class="book-block">
                <h3>老师原话 <small>ASR · 按时间顺序，保留识别原文</small></h3>
                <div v-if="ch.asr.length" class="asr-quotes">
                  <div v-for="q in ch.asr" :key="q.unit_id" class="quote-row">
                    <span class="quote-time">{{ fmtAsrTime(q.start_ms) }}</span>
                    <p>{{ q.text }}</p>
                  </div>
                </div>
                <p v-else class="block-empty">{{ ch.session_note || '本页没有识别到老师口播。' }}</p>
              </section>
              <div class="chapter-foot">
                <span>原文均可在原片对应时间点核对</span>
                <router-link :to="watchLink" class="chapter-back">
                  回工作台看原片
                  <Icon name="arrow-right" :size="13" />
                </router-link>
              </div>
            </article>

            <article v-if="handout.loose_asr.length" id="loose" class="book-chapter">
              <div class="chapter-top">
                <span class="chapter-no">附</span>
                <span class="chapter-time">未能归入课件页</span>
              </div>
              <h2>衔接与补充口播</h2>
              <div class="asr-quotes">
                <div v-for="q in handout.loose_asr" :key="q.unit_id" class="quote-row">
                  <span class="quote-time">{{ fmtAsrTime(q.start_ms) }}</span>
                  <p>{{ q.text }}</p>
                </div>
              </div>
            </article>

            <section v-if="handout.self_test.length" id="selftest" class="book-appendix">
              <div class="chapter-top">
                <span class="chapter-no">附录 A</span>
                <span class="chapter-time">配套自测</span>
              </div>
              <h2>合上讲义，你还能答出来吗？</h2>
              <p class="appendix-note">
                题目来自本项目题库（由视频内容编写）；<strong>不给答案</strong>。先自己作答，再点击“回原片核对”看对应时间点的证据。
              </p>
              <ul class="quiz-list">
                <li v-for="q in handout.self_test" :key="`${q.id}-${q.query}`" class="quiz-item">
                  <span class="quiz-id">{{ q.id }}</span>
                  <span class="quiz-type">{{ q.type_cn }}</span>
                  <span class="quiz-q">{{ q.query }}</span>
                  <span class="quiz-hint">{{ q.time_hints.join(' / ') || '—' }}</span>
                  <router-link :to="searchLink(q.query)" class="quiz-link">回原片核对 →</router-link>
                </li>
              </ul>
            </section>

            <section class="book-appendix book-meta">
              <div class="chapter-top">
                <span class="chapter-no">附录 B</span>
                <span class="chapter-time">原始记录与生成说明</span>
              </div>
              <h2>这本书从哪里来</h2>
              <dl class="meta-grid">
                <dt>视频 ID</dt><dd class="mono">{{ handout.video.id }}</dd>
                <dt>索引版本</dt><dd>{{ handout.video.rev }}　·　config_hash <span class="mono">{{ handout.video.config_hash }}</span></dd>
                <dt>可用通道</dt><dd>{{ handout.video.channels.join(' + ') }}</dd>
                <dt>视频时长</dt><dd>{{ fmtTime(handout.video.duration_ms) }}</dd>
                <dt>生成时间</dt><dd>{{ handout.generated_label }}</dd>
                <dt>编排方式</dt><dd>确定性抽取：OCR 课件原文 + ASR 老师原话；无生成式模型、无外部补充。</dd>
              </dl>
              <p class="appendix-note">{{ handout.source_note }}</p>
              <p class="appendix-note">PDF 提示：点击上方“打印 / 存为 PDF”，在打印对话框选择“另存为 PDF”即可；HTML 下载文件已内置打印样式。</p>
            </section>
          </div>
        </div>
      </template>
    </div>
  </main>
</template>

<style scoped>
.handout-page {
  padding: 20px 24px 56px;
}
.book-wrap {
  max-width: 1180px;
  margin: 0 auto;
}
.book-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 14px;
  padding: 8px 4px;
}
.toolbar-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--ink-2);
  font-size: 13px;
  font-weight: 600;
}
.toolbar-back:hover { color: var(--primary); }
.toolbar-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.toolbar-note { color: var(--muted); font-size: 12px; margin-right: 2px; }
.btn-tip { font-weight: 400; opacity: 0.82; font-size: 11px; margin-left: 2px; }

.book-state {
  display: flex; align-items: center; justify-content: center; gap: 10px;
  min-height: 320px; color: var(--muted); font-size: 14px;
}
.book-state.is-error { flex-direction: column; text-align: center; }
.book-state.is-error h1 { color: var(--ink); font-size: 26px; }
.state-actions { display: flex; gap: 8px; margin-top: 8px; flex-wrap: wrap; justify-content: center; }

.book-cover {
  position: relative;
  padding: 42px 44px 30px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-top: 4px solid var(--primary);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
}
.book-cover::after {
  content: '';
  position: absolute; right: -70px; top: -70px; width: 250px; height: 250px; border-radius: 50%;
  background: radial-gradient(circle, rgba(181, 69, 44, 0.1), transparent 68%);
  pointer-events: none;
}
.cover-kicker { color: var(--primary); font-size: 12px; font-weight: 700; letter-spacing: 0.08em; }
.cover-title {
  font-family: var(--font-display); font-size: clamp(28px, 3.1vw, 38px); line-height: 1.28;
  margin: 14px 0 8px; max-width: 1000px;
}
.cover-sub { font-size: 16px; color: var(--muted); margin-bottom: 20px; }
.cover-rule { height: 2px; width: 70px; background: var(--ink); margin-bottom: 16px; }
.cover-meta { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 12px; color: var(--muted); }
.cover-meta span + span::before { content: '·'; margin-right: 18px; color: var(--border-strong); }
.cover-chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 16px 0 12px; }
.cover-chip {
  display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px;
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 999px;
  font-size: 11.5px; color: var(--ink-2);
}
.cover-disclaimer {
  max-width: 940px; font-size: 11.8px; line-height: 1.7; color: var(--muted);
  padding: 10px 13px; background: var(--primary-soft); border-left: 3px solid var(--primary);
}
.cover-stats { display: flex; gap: 28px; flex-wrap: wrap; margin-top: 20px; padding-top: 14px; border-top: 1px solid var(--border); }
.cover-stats div { display: flex; align-items: baseline; gap: 7px; }
.cover-stats b { font-family: var(--font-serif-num); font-size: 25px; font-weight: 400; color: var(--primary); }
.cover-stats span { font-size: 11.5px; color: var(--muted); }

.book-layout { display: grid; grid-template-columns: 208px minmax(0, 1fr); gap: 28px; align-items: start; margin-top: 22px; }
.book-toc { position: sticky; top: calc(var(--topbar-h) + 16px); padding: 14px 0; font-size: 12.5px; }
.toc-title { font-size: 10.5px; font-weight: 700; letter-spacing: 0.14em; color: var(--primary); margin-bottom: 8px; }
.toc-link { display: flex; align-items: baseline; gap: 7px; padding: 6px 0; color: var(--ink-2); border-bottom: 1px solid var(--border); }
.toc-link:hover { color: var(--primary); }
.toc-no { font-family: var(--font-serif-num); font-size: 10.5px; color: var(--primary); flex: none; }
.toc-text { line-height: 1.35; }
.toc-link em { margin-left: auto; font-style: normal; font-family: var(--font-mono); font-size: 9.5px; color: var(--muted-2); flex: none; }
.toc-foot { margin-top: 14px; color: var(--muted-2); font-size: 11px; line-height: 1.6; }

.book-main { min-width: 0; display: flex; flex-direction: column; gap: 20px; }
.book-chapter, .book-appendix {
  background: var(--surface); border: 1px solid var(--border); padding: 30px 34px 24px; box-shadow: var(--shadow-xs);
  scroll-margin-top: calc(var(--topbar-h) + 18px);
}
.chapter-top { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; color: var(--primary); font-size: 11px; font-weight: 700; letter-spacing: 0.08em; }
.chapter-time { color: var(--muted); font-weight: 400; font-family: var(--font-mono); font-size: 10.5px; letter-spacing: 0; }
.book-chapter h2, .book-appendix h2 { font-family: var(--font-display); font-size: clamp(23px, 2.5vw, 31px); line-height: 1.28; margin: 10px 0 16px; overflow-wrap: anywhere; }
.chapter-figure { margin: 4px 0 22px; }
.chapter-figure img { display: block; width: 100%; border: 1px solid var(--border); background: #fff; }
.chapter-figure figcaption { margin-top: 7px; font-size: 11px; color: var(--muted); text-align: center; }
.book-block { margin: 18px 0 22px; }
.book-block h3 { font-size: 13px; color: var(--primary); margin-bottom: 9px; }
.book-block h3 small { font-weight: 400; font-size: 10.5px; color: var(--muted); margin-left: 8px; }
.ocr-lines p { border-left: 2px solid var(--border-strong); background: var(--surface-2); padding: 5px 11px; margin: 4px 0; font-size: 13.5px; line-height: 1.65; color: var(--ink-2); }
.asr-quotes { display: flex; flex-direction: column; }
.quote-row { display: flex; gap: 12px; align-items: baseline; padding: 7px 0; border-bottom: 1px dashed var(--border); }
.quote-row:last-child { border-bottom: none; }
.quote-time { font-family: var(--font-mono); font-size: 11px; color: var(--primary); flex: none; min-width: 40px; }
.quote-row p { font-size: 13.5px; line-height: 1.72; color: var(--ink-2); }
.block-empty { font-size: 12px; color: var(--muted); padding: 6px 0; }
.chapter-foot { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; padding-top: 12px; border-top: 1px solid var(--border); color: var(--muted-2); font-size: 11px; }
.chapter-back { display: inline-flex; align-items: center; gap: 4px; color: var(--primary); font-size: 12px; font-weight: 600; }
.book-appendix { border-top: 3px solid var(--ink); }
.appendix-note { font-size: 12px; color: var(--muted); line-height: 1.7; margin-top: 6px; }
.quiz-list { margin-top: 12px; }
.quiz-item { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 10px; padding: 8px 0; border-bottom: 1px solid var(--border); font-size: 12.5px; }
.quiz-id { font-family: var(--font-mono); font-size: 11px; color: var(--primary); min-width: 40px; }
.quiz-type { font-size: 10.5px; color: var(--muted); border: 1px solid var(--border); border-radius: 4px; padding: 1px 5px; }
.quiz-q { color: var(--ink-2); font-weight: 600; }
.quiz-hint { margin-left: auto; font-family: var(--font-mono); font-size: 10.5px; color: var(--muted-2); }
.quiz-link { color: var(--primary); font-size: 11.5px; font-weight: 600; white-space: nowrap; }
.meta-grid { display: grid; grid-template-columns: 118px minmax(0, 1fr); gap: 5px 14px; font-size: 12px; margin: 10px 0 8px; }
.meta-grid dt { color: var(--muted); }
.meta-grid dd { color: var(--ink-2); overflow-wrap: anywhere; }
.mono { font-family: var(--font-mono); font-size: 11px; }

@media (max-width: 900px) {
  .handout-page { padding: 12px 12px 38px; }
  .book-cover { padding: 26px 20px 22px; }
  .book-layout { grid-template-columns: minmax(0, 1fr); gap: 12px; }
  .book-toc { position: static; display: none; }
  .book-chapter, .book-appendix { padding: 22px 18px 18px; }
  .cover-meta span + span::before { margin-right: 6px; }
  .cover-meta { gap: 4px 8px; }
  .quiz-hint { margin-left: 56px; }
  .meta-grid { grid-template-columns: 86px minmax(0, 1fr); }
}

@media print {
  :global(.topbar), :global(.app-footer), :global(.skip-link) { display: none !important; }
  :global(.app-main) { padding: 0 !important; }
  .handout-page { padding: 0; }
  .book-wrap { max-width: none; }
  .no-print { display: none !important; }
  .book-layout { display: block; margin: 0; }
  .book-cover { border: none; box-shadow: none; page-break-after: always; padding: 10mm 0; }
  .book-main { gap: 0; display: block; }
  .book-chapter, .book-appendix { border: none; box-shadow: none; padding: 0; page-break-before: always; }
  .book-chapter { break-before: page; }
  .book-chapter h2 { font-size: 22pt; }
  .cover-title { font-size: 30pt; }
  .quote-row, .ocr-lines p, .chapter-figure { break-inside: avoid; }
  .chapter-figure img { max-height: 85mm; width: auto; max-width: 100%; margin: 0 auto; }
}
</style>
