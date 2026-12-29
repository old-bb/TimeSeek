<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { errorInfo, listVideos, runAssistantPlan, runAssistantQA } from '../api'
import type { AssistantEvidence, PlanDay, PlanResponse, QAResponse, SearchMode, StudentReview, Video } from '../types'
import AgentPanel from '../components/AgentPanel.vue'
import Icon from '../components/Icon.vue'
import PracticePanel from '../components/PracticePanel.vue'

/**
 * 学习助手：默认是“知识点闯关”，问一句 / 排个计划收在二级入口。
 * 基础题来自课件原文；过关才解锁下一章；进阶题可选，由外接大模型 API 生成。
 */
type Tab = 'practice' | 'qa' | 'plan'

const route = useRoute()
const router = useRouter()
const initialTab: Tab =
  route.query.tab === 'plan' || route.query.mode === 'plan'
    ? 'plan'
    : route.query.tab === 'qa' || route.query.mode === 'qa'
      ? 'qa'
      : 'practice'
const tab = ref<Tab>(initialTab)
const videos = ref<Video[]>([])
const videoError = ref('')
const selectedVideo = ref('')
const readyVideos = computed(() => videos.value.filter((v) => !!v.active_rev))

const query = ref(typeof route.query.q === 'string' ? route.query.q.slice(0, 200) : '')
const studentAnswer = ref('')
const mode = ref<SearchMode>('fusion')
const qaLoading = ref(false)
const qaError = ref('')
const qaResult = ref<QAResponse | null>(null)
let qaController: AbortController | null = null

const dayCount = ref(7)
const minutesPerDay = ref(30)
const goal = ref('期末速成')
const planLoading = ref(false)
const planError = ref('')
const planResult = ref<PlanResponse | null>(null)
let planController: AbortController | null = null

const examples = ['Early Stopping 是什么？', '为什么训练效果变好，换一批数据反而差了？', '早停时保留哪一版模型？']

const greeting = (() => {
  const h = new Date().getHours()
  return h < 11 ? '早上好' : h < 18 ? '下午好' : '晚上好'
})()
const greetSub = computed(() => {
  if (tab.value === 'qa') return '想弄懂哪句话，直接问我。'
  if (tab.value === 'plan') return '排一个能执行的复习计划。'
  return '按知识点一关一关过：一次全对，才解锁下一章。'
})
const planVideoId = computed(() => selectedVideo.value || readyVideos.value[0]?.id || '')

async function loadVideos(): Promise<void> {
  videoError.value = ''
  try {
    const res = await listVideos()
    videos.value = res.items || []
    const preferred = readyVideos.value.find((v) => v.name.includes('早停')) || readyVideos.value[0]
    selectedVideo.value = preferred?.id || ''
    if (readyVideos.value.length === 0) planError.value = '视频库还没有可用的视频。'
  } catch (err) {
    videoError.value = errorInfo(err).message
  }
}

function chooseExample(q: string): void {
  query.value = q
  qaError.value = ''
}
function switchTab(next: Tab): void {
  tab.value = next
  if (next === 'plan' && !selectedVideo.value) selectedVideo.value = readyVideos.value[0]?.id || ''
  const query = { ...route.query }
  if (next === 'practice') {
    delete query.tab
    delete query.mode
  } else {
    query.tab = next
    delete query.mode
  }
  void router.replace({ query })
}
function errorMessage(err: unknown): string {
  return errorInfo(err).message || '出了点小问题，再试一次吧。'
}

async function submitQA(): Promise<void> {
  const q = query.value.trim()
  if (!q) {
    qaError.value = '先写一句你想问的问题吧。'
    return
  }
  qaError.value = ''
  qaController?.abort()
  qaController = new AbortController()
  qaLoading.value = true
  qaResult.value = null
  try {
    qaResult.value = await runAssistantQA(
      { query: q, video_id: selectedVideo.value || undefined, student_answer: studentAnswer.value.trim() || undefined, mode: mode.value, top_k: 3 },
      qaController.signal,
    )
  } catch (err) {
    if ((err as { name?: string })?.name !== 'AbortError') qaError.value = errorMessage(err)
  } finally {
    qaLoading.value = false
  }
}

async function submitPlan(): Promise<void> {
  if (!planVideoId.value) {
    planError.value = '先选一个视频吧。'
    return
  }
  const days = Number(dayCount.value)
  const minutes = Number(minutesPerDay.value)
  if (!Number.isFinite(days) || days < 1 || days > 30) {
    planError.value = '天数写 1–30 天之间。'
    return
  }
  if (!Number.isFinite(minutes) || minutes < 10 || minutes > 240) {
    planError.value = '每天分钟数写 10–240 之间。'
    return
  }
  planError.value = ''
  planController?.abort()
  planController = new AbortController()
  planLoading.value = true
  planResult.value = null
  try {
    planResult.value = await runAssistantPlan(
      { video_id: planVideoId.value, days: Math.round(days), minutes_per_day: Math.round(minutes), goal: goal.value.trim() || '期末速成' },
      planController.signal,
    )
  } catch (err) {
    if ((err as { name?: string })?.name !== 'AbortError') planError.value = errorMessage(err)
  } finally {
    planLoading.value = false
  }
}

/* ---------- QA display helpers (no extra content, only friendlier framing) ---------- */
const answerHeading = computed(() => {
  const r = qaResult.value
  if (!r) return ''
  if (r.student_review) return '助教的参考回答'
  if (r.final.tone === 'good') return '视频里是这样说的'
  if (r.final.tone === 'warn') return '只找到一点线索'
  return '视频里没有提到'
})
const sourceCards = computed<AssistantEvidence[]>(() => qaResult.value?.evidence.slice(0, 3) || [])
const nextChapterLink = computed(() => {
  const r = qaResult.value
  if (!r) return '/'
  const vid = r.evidence[0]?.video_id || r.video_id || selectedVideo.value || ''
  const ch = r.final.next_step.chapter
  return `/handout/${encodeURIComponent(vid)}${ch ? `#ch${ch}` : ''}`
})
const nextChapterLabel = computed(() => {
  const r = qaResult.value
  if (!r) return ''
  if (r.final.next_step.chapter) return `读第 ${r.final.next_step.chapter} 章「${r.final.next_step.title}」`
  return '打开配套讲义'
})
const studentFeedback = computed(() => {
  const sr = qaResult.value?.student_review
  if (!sr) return null
  const title =
    sr.verdict === 'supported'
      ? '这份回答，视频能支持'
      : sr.verdict === 'partial'
        ? '方向对，但还可以更完整'
        : sr.verdict === 'unsupported'
          ? '这份回答，和视频对不上'
          : '这段视频里没有足够依据判断'
  const line =
    sr.verdict === 'supported'
      ? '主要内容都能在视频原文里找到依据。'
      : sr.verdict === 'partial'
        ? '部分内容对得上，不过还有些地方可以补。'
        : sr.verdict === 'unsupported'
          ? '和视频原文对得上的内容不多，建议回看后再答。'
          : '先确认问题是不是属于这段视频，再作判断。'
  return { sr, title, line }
})
const studentTone = (sr: StudentReview) => `tone-${sr.tone}`

function searchLink(q: string, videoId?: string): string {
  return `/watch/${encodeURIComponent(videoId || selectedVideo.value)}?q=${encodeURIComponent(q)}&mode=fusion`
}
function watchLink(videoId: string, startMs?: number | null): string {
  const base = `/watch/${encodeURIComponent(videoId)}`
  return typeof startMs === 'number' && Number.isFinite(startMs)
    ? `${base}?t=${Math.max(0, Math.round(startMs))}&from=plan`
    : base
}
function handoutLink(videoId: string, chapter?: number | null): string {
  return `/handout/${encodeURIComponent(videoId)}${chapter ? `#ch${chapter}` : ''}`
}
function sourceWatchLink(e: AssistantEvidence, q: string): string {
  return `${searchLink(q, e.video_id)}&t=${Math.max(0, Math.round(e.start_ms))}&from=assistant`
}

/* ---------- plan display helpers ---------- */
function dayHeading(day: PlanDay): string {
  if (day.kind === 'review') return '复盘与自测'
  const nums = day.tasks.map((t) => t.chapter).filter((x): x is number => typeof x === 'number')
  return nums.length > 1 ? `第 ${nums[0]}–${nums[nums.length - 1]} 章` : `第 ${nums[0]} 章`
}
function dayTestCount(day: PlanDay): number {
  return day.tasks.reduce((n, t) => n + t.self_test.length, 0)
}
const planVideo = computed(() => planResult.value?.video.id || planVideoId.value)
const tight = computed(() => planResult.value?.final.verdict === 'tight')
const planFirstStart = computed(() => {
  const task = planResult.value?.schedule.find((d) => d.kind === 'study')?.tasks[0]
  return typeof task?.start_ms === 'number' ? task.start_ms : null
})

watch([selectedVideo], () => {
  qaResult.value = null
  planResult.value = null
  qaError.value = ''
  planError.value = ''
})
onMounted(loadVideos)
</script>

<template>
  <main class="assistant-page">
    <div class="assistant-wrap">
      <header class="greet">
        <div class="greet-copy">
          <p class="greet-kicker">TimeSeek 学习助手</p>
          <h1>{{ greeting }}，今天怎么样？</h1>
          <p class="greet-sub">{{ greetSub }}</p>
        </div>
        <nav class="greet-tools" aria-label="AI 助教其他入口">
          <template v-if="tab === 'practice'">
            <button type="button" class="greet-link" @click="switchTab('qa')">问一句</button>
            <button type="button" class="greet-link" @click="switchTab('plan')">排个计划</button>
          </template>
          <button v-else type="button" class="greet-link is-back" @click="switchTab('practice')">
            <Icon name="arrow-left" :size="13" /> 回到闯关
          </button>
        </nav>
      </header>

      <p v-if="videoError" class="inline-error">视频库没加载出来：{{ videoError }} <button type="button" class="text-btn" @click="loadVideos">再试一次</button></p>

      <div v-if="readyVideos.length" class="video-line">
        <span>在</span>
        <select id="assistant-video" v-model="selectedVideo" class="video-select" aria-label="选择视频">
          <option v-for="v in readyVideos" :key="v.id" :value="v.id">{{ v.name }}</option>
        </select>
        <span>里</span>
      </div>
      <p v-else-if="!videoError" class="inline-error">视频库还没有可用的视频，先去<a href="/">视频库</a>导入一段吧。</p>

      <!-- ================= 知识点闯关（默认） ================= -->
      <PracticePanel v-if="tab === 'practice'" :video-id="selectedVideo" />

      <!-- ================= 问一句 ================= -->
      <template v-else-if="tab === 'qa'">
        <section class="ask-card" aria-label="提问">
          <textarea
            v-model="query"
            class="ask-input"
            rows="2"
            maxlength="200"
            placeholder="比如：Early Stopping 是什么？"
            aria-label="你的问题"
            @keydown.ctrl.enter="submitQA"
          ></textarea>
          <div class="ask-bar">
            <div class="examples">
              <button v-for="ex in examples" :key="ex" type="button" class="example-chip" @click="chooseExample(ex)">{{ ex }}</button>
            </div>
            <div class="ask-actions">
              <select v-model="mode" class="tiny-select" aria-label="找法">
                <option value="fusion">声音 + 画面</option>
                <option value="asr">只听声音</option>
                <option value="ocr">只看画面</option>
                <option value="keyword">只按字面</option>
              </select>
              <button type="button" class="ask-btn" :disabled="qaLoading" @click="submitQA">
                {{ qaLoading ? '正在翻视频…' : '问助教' }}
                <Icon v-if="!qaLoading" name="arrow-right" :size="15" />
              </button>
            </div>
          </div>
        </section>

        <details class="extra" :open="!!studentAnswer">
          <summary>顺便检查一份同学的回答（可选）</summary>
          <textarea v-model="studentAnswer" class="extra-input" rows="3" maxlength="2000" placeholder="把同学的回答贴在这里，我会顺带说说哪里对得上、哪里还可以补。"></textarea>
        </details>

        <p v-if="qaError" class="inline-error">{{ qaError }}</p>

        <section v-if="qaResult" class="result-area" aria-live="polite">
          <article class="answer-card" :class="`tone-${qaResult.final.tone}`">
            <p class="answer-kicker">{{ answerHeading }}</p>
            <div class="answer-body">{{ qaResult.final.answer }}</div>
            <div class="answer-links">
              <router-link v-if="nextChapterLink" :to="nextChapterLink" class="text-link">{{ nextChapterLabel }} <span aria-hidden="true">→</span></router-link>
              <router-link v-if="qaResult.evidence.length" :to="sourceWatchLink(qaResult.evidence[0], qaResult.query)" class="text-link is-muted">回看这段原片 <span aria-hidden="true">→</span></router-link>
            </div>
          </article>

          <section v-if="studentFeedback" class="feedback-card" :class="studentTone(studentFeedback.sr)">
            <div class="feedback-head">
              <span class="feedback-mark" aria-hidden="true">{{ studentFeedback.sr.verdict === 'supported' ? '✓' : studentFeedback.sr.verdict === 'partial' ? '~' : '!' }}</span>
              <h3>{{ studentFeedback.title }}</h3>
            </div>
            <p class="feedback-line">{{ studentFeedback.line }}</p>
            <ul v-if="studentFeedback.sr.missing_clauses.length || studentFeedback.sr.unsupported_terms.length" class="feedback-list">
              <li v-for="(m, i) in studentFeedback.sr.missing_clauses.slice(0, 2)" :key="i">还可以提到：{{ m }}</li>
              <li v-if="studentFeedback.sr.unsupported_terms.length">视频里没出现这些词：{{ studentFeedback.sr.unsupported_terms.join('、') }}</li>
            </ul>
            <p class="feedback-meta">和原文重合约 {{ studentFeedback.sr.coverage }}% · {{ studentFeedback.sr.has_citation ? '引用了时间/页码' : '没有引用时间/页码' }}</p>
          </section>

          <section v-if="sourceCards.length" class="sources">
            <h3>视频出处</h3>
            <div class="source-list">
              <article v-for="e in sourceCards" :key="e.evidence_id" class="source-row">
                <router-link :to="sourceWatchLink(e, qaResult.query)" class="source-time">{{ e.time }}</router-link>
                <div class="source-copy">
                  <p class="source-quote">{{ e.text }}</p>
                </div>
                <router-link :to="sourceWatchLink(e, qaResult.query)" class="source-go" :aria-label="`回看 ${e.time} 的原片`">回看 <span aria-hidden="true">→</span></router-link>
              </article>
            </div>
          </section>

          <AgentPanel :agents="qaResult.agents" :consensus="qaResult.consensus" :dissent="qaResult.dissent" />
        </section>
      </template>

      <!-- ================= 排个计划 ================= -->
      <template v-else>
        <section class="ask-card plan-card" aria-label="学习计划设置">
          <div class="plan-fields">
            <label class="plan-field">
              <span>还有几天</span>
              <div class="number-box"><input v-model.number="dayCount" type="number" min="1" max="30" step="1" :disabled="planLoading" aria-label="还有几天" /><em>天</em></div>
            </label>
            <label class="plan-field">
              <span>每天能学</span>
              <div class="number-box"><input v-model.number="minutesPerDay" type="number" min="10" max="240" step="5" :disabled="planLoading" aria-label="每天多少分钟" /><em>分钟</em></div>
            </label>
            <label class="plan-field is-wide">
              <span>这次想达到</span>
              <input v-model="goal" type="text" maxlength="80" class="goal-input" placeholder="期末速成" :disabled="planLoading" aria-label="学习目标" />
            </label>
          </div>
          <div class="ask-bar plan-bar">
            <p class="plan-hint">按视频的章节来排；多出来的天数会变成复盘日。</p>
            <button type="button" class="ask-btn" :disabled="planLoading" @click="submitPlan">
              {{ planLoading ? '正在排…' : '排学习计划' }}
              <Icon v-if="!planLoading" name="arrow-right" :size="15" />
            </button>
          </div>
        </section>

        <p v-if="planError" class="inline-error">{{ planError }}</p>

        <section v-if="planResult" class="result-area plan-result" aria-live="polite">
          <header class="plan-head">
            <div>
              <p class="answer-kicker">你的学习计划</p>
              <h2>{{ planResult.goal }} <span>· {{ planResult.params.days }} 天</span></h2>
              <p class="plan-sub">每天 {{ planResult.params.minutes_per_day }} 分钟 · 覆盖 {{ planResult.final.chapters }} 章 · 内容约 {{ planResult.final.total_estimated_minutes }} 分钟</p>
            </div>
            <span class="plan-badge" :class="{ 'is-tight': tight }">{{ tight ? '时间偏紧' : '时间刚好' }}</span>
          </header>
          <p v-if="tight" class="tight-note">照现在的时间有点赶：预计要 {{ planResult.final.total_estimated_minutes }} 分钟。可以把每天时间加一点，或把天数拉长。</p>

          <div class="day-list">
            <article v-for="day in planResult.schedule" :key="day.day" class="day-card" :class="{ 'is-review': day.kind === 'review' }">
              <span class="day-no">{{ day.day }}</span>
              <div class="day-body">
                <header class="day-head">
                  <h3>{{ dayHeading(day) }}</h3>
                  <p class="day-min">{{ day.minutes }} 分钟</p>
                  <span v-if="day.kind === 'study' && dayTestCount(day)" class="day-test">{{ dayTestCount(day) }} 道自测</span>
                </header>
                <div v-if="day.kind === 'review'" class="review-line">
                  翻一翻讲义目录，把自测再做一遍；想不起来的地方回原片看。
                </div>
                <div v-else class="day-tasks">
                  <div v-for="task in day.tasks" :key="task.chapter ?? task.title" class="day-task">
                    <div class="task-top">
                      <router-link :to="handoutLink(planVideo, task.chapter)" class="task-title">{{ task.title }} <span aria-hidden="true">→</span></router-link>
                      <span class="task-time">{{ task.time_range }}</span>
                    </div>
                    <p class="task-flow">读讲义 · 回看原片 · 合上复述</p>
                  </div>
                </div>
              </div>
            </article>
          </div>

          <div class="plan-foot">
            <router-link :to="handoutLink(planVideo)" class="btn btn-primary btn-sm">打开配套讲义</router-link>
            <router-link v-if="planResult.final.self_test_total" :to="`${handoutLink(planVideo)}#selftest`" class="btn btn-ghost btn-sm">做课后自测</router-link>
            <router-link :to="watchLink(planVideo, planFirstStart)" class="btn btn-ghost btn-sm">回看原片</router-link>
            <span class="plan-foot-hint">按视频章节估算，不是老师官方安排；可以回来改天数重排。</span>
          </div>

          <AgentPanel :agents="planResult.agents" :consensus="planResult.consensus" :dissent="planResult.dissent" />
        </section>
      </template>
    </div>
  </main>
</template>

<style scoped>
.assistant-page { padding: 48px 24px 74px; background: radial-gradient(1100px 480px at 50% -210px, rgba(255, 253, 248, 0.9), transparent 72%), var(--bg); }
.assistant-wrap { max-width: 980px; margin: 0 auto; }

.greet { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; flex-wrap: wrap; padding: 8px 2px 26px; }
.greet-copy { min-width: 0; }
.greet-kicker { font-size: 12px; letter-spacing: 0.12em; color: var(--primary); font-weight: 700; }
.greet h1 { font-family: var(--font-display); font-size: clamp(34px, 4.8vw, 52px); line-height: 1.3; margin: 10px 0 8px; letter-spacing: -0.02em; }
.greet-sub { color: var(--muted); font-size: 15.5px; }
.greet-tools { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; padding-top: 8px; }
.greet-link {
  display: inline-flex; align-items: center; gap: 3px; border: none; background: none; padding: 3px 0;
  font-family: inherit; font-size: 13px; color: var(--muted); cursor: pointer; border-bottom: 1px dashed transparent;
}
.greet-link:hover { color: var(--primary); border-color: var(--primary-border); }
.greet-link.is-back { color: var(--ink-2); }

.video-line { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; color: var(--muted); font-size: 13.5px; margin-bottom: 12px; }
.video-select { max-width: min(100%, 450px); padding: 5px 26px 5px 2px; border: none; border-bottom: 1px solid var(--border-strong); background: transparent; color: var(--ink); font-family: var(--font-display); font-size: 15px; font-weight: 700; outline: none; cursor: pointer; }
.video-select:focus { border-color: var(--primary); }

.ask-card { background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: 18px 20px 15px; box-shadow: 0 1px 2px rgba(31, 28, 23, 0.03), 0 18px 38px -34px rgba(64, 42, 21, 0.35); }
.ask-input { width: 100%; border: none; background: transparent; resize: vertical; outline: none; color: var(--ink); font-family: var(--font-display); font-size: clamp(19px, 2.3vw, 25px); line-height: 1.55; padding: 2px 0 10px; min-height: 66px; }
.ask-input::placeholder { color: var(--muted-2); font-weight: 400; }
.ask-bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding-top: 11px; border-top: 1px solid var(--border); }
.examples { display: flex; flex-wrap: wrap; gap: 5px 14px; }
.example-chip { background: none; border: none; padding: 2px 0; font-family: inherit; font-size: 12.5px; color: var(--muted); cursor: pointer; border-bottom: 1px dashed transparent; }
.example-chip:hover { color: var(--primary); border-color: var(--primary-border); }
.ask-actions { display: flex; align-items: center; gap: 9px; margin-left: auto; }
.tiny-select { border: none; background: transparent; color: var(--muted); font-family: inherit; font-size: 12.5px; padding: 4px 2px; cursor: pointer; outline: none; }
.tiny-select:focus { color: var(--ink); }
.ask-btn { display: inline-flex; align-items: center; gap: 6px; border: none; border-radius: 999px; background: var(--ink); color: #fbf8f1; padding: 9px 18px; font-family: inherit; font-size: 14px; font-weight: 600; cursor: pointer; transition: background 0.16s ease, transform 0.16s ease; }
.ask-btn:hover:not(:disabled) { background: var(--primary); }
.ask-btn:disabled { opacity: 0.62; cursor: default; }

.extra { margin: 12px 2px 0; }
.extra summary { width: fit-content; list-style: none; cursor: pointer; color: var(--muted); font-size: 13px; }
.extra summary::-webkit-details-marker { display: none; }
.extra summary::before { content: '＋ '; color: var(--primary); }
.extra[open] summary::before { content: '－ '; }
.extra summary:hover { color: var(--primary); }
.extra-input { width: 100%; margin-top: 9px; border: 1px solid var(--border); border-radius: 12px; background: var(--surface); padding: 12px 14px; font-family: inherit; font-size: 14px; line-height: 1.7; color: var(--ink); resize: vertical; outline: none; }
.extra-input:focus { border-color: var(--primary-border); }
.inline-error { color: var(--danger); font-size: 13.5px; margin: 12px 2px; }
.text-btn { border: none; background: none; color: var(--primary); text-decoration: underline; cursor: pointer; font-family: inherit; font-size: inherit; padding: 0; }

.result-area { margin-top: 22px; }
.answer-card { background: var(--surface); border: 1px solid var(--border); border-left: 4px solid var(--muted-2); border-radius: 6px 16px 16px 6px; padding: 24px 26px 18px; }
.answer-card.tone-good { border-left-color: var(--ok); }
.answer-card.tone-warn { border-left-color: #c58b34; }
.answer-card.tone-bad { border-left-color: var(--danger); }
.answer-kicker { font-size: 11.5px; font-weight: 700; letter-spacing: 0.1em; color: var(--primary); }
.answer-body { margin-top: 10px; font-size: 17px; line-height: 1.95; color: var(--ink); white-space: pre-wrap; overflow-wrap: anywhere; font-family: "Noto Serif SC", "Songti SC", "STSong", "SimSun", serif; }
.answer-links { display: flex; flex-wrap: wrap; gap: 5px 20px; margin-top: 13px; }
.text-link { color: var(--primary); font-size: 13.5px; font-weight: 600; text-decoration: none; }
.text-link:hover { color: var(--primary-strong); }
.text-link.is-muted { color: var(--muted); font-weight: 400; }

.feedback-card { margin-top: 12px; background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 16px 20px 13px; }
.feedback-head { display: flex; align-items: center; gap: 9px; }
.feedback-mark { display: inline-flex; align-items: center; justify-content: center; width: 23px; height: 23px; border-radius: 50%; background: var(--surface-2); color: var(--ink-2); font-size: 13px; font-weight: 700; }
.feedback-card.tone-good .feedback-mark { background: var(--ok-soft); color: var(--ok); }
.feedback-card.tone-warn .feedback-mark { background: var(--warn-soft); color: var(--warn); }
.feedback-card.tone-bad .feedback-mark { background: var(--danger-soft); color: var(--danger); }
.feedback-head h3 { font-family: var(--font-display); font-size: 18px; }
.feedback-line { margin-top: 5px; font-size: 13.5px; color: var(--ink-2); line-height: 1.7; }
.feedback-list { margin-top: 7px; display: flex; flex-direction: column; gap: 2px; }
.feedback-list li { position: relative; padding-left: 12px; font-size: 12.5px; line-height: 1.7; color: var(--muted); }
.feedback-list li::before { content: '·'; position: absolute; left: 0; color: var(--primary); }
.feedback-meta { margin-top: 8px; font-size: 11.5px; color: var(--muted-2); }

.sources { margin-top: 26px; }
.sources > h3 { font-size: 12.5px; font-weight: 700; letter-spacing: 0.08em; color: var(--muted); margin-bottom: 6px; }
.source-list { border-top: 1px solid var(--border); }
.source-row { display: flex; align-items: flex-start; gap: 14px; padding: 13px 2px; border-bottom: 1px solid var(--border); }
.source-time { flex: none; font-family: var(--font-serif-num); font-size: 15px; color: var(--primary); text-decoration: none; padding-top: 1px; min-width: 44px; }
.source-time:hover { text-decoration: underline; }
.source-copy { flex: 1; min-width: 0; }
.source-quote { font-size: 14px; line-height: 1.8; color: var(--ink); white-space: pre-wrap; overflow-wrap: anywhere; }
.source-go { flex: none; align-self: center; font-size: 12.5px; color: var(--muted); text-decoration: none; white-space: nowrap; }
.source-go:hover { color: var(--primary); }

/* plan */
.plan-card { padding: 20px 22px 16px; }
.plan-fields { display: grid; grid-template-columns: 150px 170px minmax(0, 1fr); gap: 18px; align-items: end; }
.plan-field { display: flex; flex-direction: column; gap: 6px; font-size: 13px; color: var(--muted); }
.plan-field.is-wide { min-width: 0; }
.number-box { display: flex; align-items: baseline; gap: 5px; border-bottom: 1px solid var(--border-strong); padding-bottom: 3px; }
.number-box input { width: 58px; border: none; background: transparent; outline: none; padding: 0; font-family: var(--font-display); font-size: 26px; font-weight: 700; color: var(--ink); }
.number-box em { font-style: normal; font-size: 12.5px; color: var(--muted); }
.goal-input { border: none; border-bottom: 1px solid var(--border-strong); background: transparent; outline: none; padding: 2px 0 7px; font-family: var(--font-display); font-size: 21px; color: var(--ink); width: 100%; }
.goal-input:focus, .number-box:focus-within { border-color: var(--primary); }
.plan-hint { font-size: 12.5px; color: var(--muted-2); margin: 0; }
.plan-bar { align-items: center; }

.plan-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 4px; }
.plan-head h2 { font-family: var(--font-display); font-size: clamp(28px, 3.5vw, 39px); margin: 5px 0 4px; line-height: 1.3; }
.plan-head h2 span { color: var(--muted); font-weight: 400; font-size: 0.72em; }
.plan-sub { font-size: 14px; color: var(--muted); }
.plan-badge { flex: none; font-size: 12.5px; font-weight: 600; color: var(--ok); background: var(--ok-soft); border: 1px solid var(--ok-border); border-radius: 999px; padding: 4px 11px; margin-top: 9px; }
.plan-badge.is-tight { color: var(--warn); background: var(--warn-soft); border-color: var(--warn-border); }
.tight-note { margin: 8px 0 2px; padding: 9px 12px; background: var(--warn-soft); border-left: 3px solid var(--warn); color: var(--ink-2); font-size: 13px; line-height: 1.7; border-radius: 0 8px 8px 0; }

.day-list { margin-top: 14px; border-top: 1px solid var(--border); }
.day-card { display: flex; align-items: flex-start; gap: 15px; padding: 17px 2px; border-bottom: 1px solid var(--border); }
.day-no { flex: none; width: 34px; height: 34px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; background: var(--ink); color: #fbf8f1; font-family: var(--font-serif-num); font-size: 14px; }
.day-card.is-review .day-no { background: var(--surface-3); color: var(--ink-2); }
.day-body { flex: 1; min-width: 0; }
.day-head { display: flex; align-items: baseline; flex-wrap: wrap; gap: 4px 10px; }
.day-head h3 { font-family: var(--font-display); font-size: 20px; line-height: 1.4; }
.day-min { font-size: 12px; color: var(--muted-2); }
.day-test { margin-left: auto; font-size: 12px; color: var(--primary); background: var(--primary-soft); border-radius: 999px; padding: 3px 9px; }
.day-tasks { display: flex; flex-direction: column; gap: 10px; margin-top: 7px; }
.day-task + .day-task { padding-top: 11px; border-top: 1px dashed var(--border); }
.task-top { display: flex; align-items: baseline; flex-wrap: wrap; gap: 6px 12px; }
.task-title { font-family: var(--font-display); font-size: 18px; color: var(--ink); text-decoration: none; line-height: 1.45; }
.task-title:hover { color: var(--primary); }
.task-time { font-family: var(--font-serif-num); font-size: 12px; color: var(--muted); }
.task-flow { font-size: 12.5px; color: var(--muted); margin-top: 2px; letter-spacing: 0.01em; }
.review-line { color: var(--muted); font-size: 14px; line-height: 1.8; margin-top: 5px; }
.plan-foot { display: flex; align-items: center; flex-wrap: wrap; gap: 9px 12px; margin-top: 16px; }
.plan-foot-hint { font-size: 12px; color: var(--muted-2); margin-left: 3px; }

@media (max-width: 760px) {
  .assistant-page { padding: 26px 13px 44px; }
  .greet { padding-bottom: 18px; }
  .greet h1 { font-size: 36px; }
  .greet-sub { font-size: 14px; }
  .ask-card { padding: 14px 14px 12px; border-radius: 15px; }
  .ask-input { font-size: 20px; }
  .ask-bar { align-items: flex-start; flex-direction: column; }
  .ask-actions { width: 100%; justify-content: space-between; margin-left: 0; }
  .plan-fields { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 13px; }
  .plan-field.is-wide { grid-column: 1 / -1; }
  .plan-bar { align-items: flex-start; }
  .answer-card { padding: 18px 16px 14px; }
  .answer-body { font-size: 16px; }
  .source-row { gap: 9px; flex-wrap: wrap; }
  .source-go { display: none; }
  .day-card { gap: 11px; }
  .day-head h3 { font-size: 18px; }
  .day-test { display: none; }
  .task-title { font-size: 16px; }
}
@media print {
  :global(.topbar), :global(.app-footer) { display: none !important; }
}
</style>
