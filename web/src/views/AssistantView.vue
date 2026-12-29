<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { errorInfo, listVideos, runAssistantPlan, runAssistantQA } from '../api'
import type { PlanResponse, QAResponse, SearchMode, StudentReview, Video } from '../types'
import AgentPanel from '../components/AgentPanel.vue'
import Icon from '../components/Icon.vue'

/**
 * AI 助教 · 多智能体评议：
 * 两个模式共用一组本地规则角色（检索员 / 课程助教 / 事实核查员 / 学习规划师 / 评议主席）。
 * - 答疑评议：只摘录/引用视频原文；可选附“同学回答”，由智能体评议其证据覆盖。
 * - 学习计划：按视频课件页与老师原话生成 N 天计划，并检查覆盖与时间预算。
 * 不调用外部大模型、不联网；页面只负责表单、结果展示与到讲义/原片的跳转。
 */
type Tab = 'qa' | 'plan'

const route = useRoute()
const tab = ref<Tab>(route.query.tab === 'plan' ? 'plan' : 'qa')
const videos = ref<Video[]>([])
const videoLoadError = ref('')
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

const examples = [
  'Early Stopping 是什么？',
  '为什么训练效果变好，换一批数据反而差了？',
  '校园停车费是多少？',
]

const selectedLabel = computed(() => {
  if (!selectedVideo.value) return '全部已就绪视频（按最佳证据）'
  return readyVideos.value.find((v) => v.id === selectedVideo.value)?.name || ''
})
const planVideoId = computed(() => selectedVideo.value || readyVideos.value[0]?.id || '')

async function loadVideos(): Promise<void> {
  videoLoadError.value = ''
  try {
    const res = await listVideos()
    videos.value = res.items || []
    const preferred = readyVideos.value.find((v) => v.name.includes('早停')) || readyVideos.value[0]
    selectedVideo.value = preferred?.id || ''
    if (tab.value === 'plan' && !selectedVideo.value) {
      planError.value = '还没有已就绪的视频，请先到视频库导入并等待解析。'
    }
  } catch (err) {
    const info = errorInfo(err)
    videoLoadError.value = info.message
  }
}

function chooseExample(q: string): void {
  query.value = q
  qaError.value = ''
}

function switchTab(next: Tab): void {
  tab.value = next
  if (next === 'plan' && !selectedVideo.value) {
    selectedVideo.value = readyVideos.value[0]?.id || ''
  }
}

function errorMessage(err: unknown): string {
  return errorInfo(err).message || '请求失败，请稍后重试。'
}

async function submitQA(): Promise<void> {
  const q = query.value.trim()
  if (!q) {
    qaError.value = '先输入一个你想问的问题（1–200 字）。'
    return
  }
  qaError.value = ''
  qaController?.abort()
  qaController = new AbortController()
  qaLoading.value = true
  qaResult.value = null
  try {
    qaResult.value = await runAssistantQA(
      {
        query: q,
        video_id: selectedVideo.value || undefined,
        student_answer: studentAnswer.value.trim() || undefined,
        mode: mode.value,
        top_k: 5,
      },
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
    planError.value = '请先选择一个已就绪的视频。'
    return
  }
  const days = Number(dayCount.value)
  const minutes = Number(minutesPerDay.value)
  if (!Number.isFinite(days) || days < 1 || days > 30) {
    planError.value = '天数须为 1–30 的整数。'
    return
  }
  if (!Number.isFinite(minutes) || minutes < 10 || minutes > 240) {
    planError.value = '每天分钟数须为 10–240。'
    return
  }
  planError.value = ''
  planController?.abort()
  planController = new AbortController()
  planLoading.value = true
  planResult.value = null
  try {
    planResult.value = await runAssistantPlan(
      {
        video_id: planVideoId.value,
        days: Math.round(days),
        minutes_per_day: Math.round(minutes),
        goal: goal.value.trim() || '期末速成',
      },
      planController.signal,
    )
  } catch (err) {
    if ((err as { name?: string })?.name !== 'AbortError') planError.value = errorMessage(err)
  } finally {
    planLoading.value = false
  }
}

function watchSearchLink(videoId: string, q: string): string {
  return `/watch/${encodeURIComponent(videoId)}?q=${encodeURIComponent(q)}&mode=fusion`
}
function watchLink(videoId: string): string {
  return `/watch/${encodeURIComponent(videoId)}`
}
function handoutLink(videoId: string, chapter?: number | null): string {
  return `/handout/${encodeURIComponent(videoId)}${chapter ? `#ch${chapter}` : ''}`
}
function handoutForNext(next: { chapter: number | null } | undefined | null): string {
  const vid = qaResult.value?.evidence[0]?.video_id || selectedVideo.value || readyVideos.value[0]?.id || ''
  return vid ? handoutLink(vid, next?.chapter ?? null) : '/'
}
function evidenceLink(e: { video_id: string }, q: string): string {
  return watchSearchLink(e.video_id, q)
}
function studentTone(sr: StudentReview): string {
  return `tone-${sr.tone}`
}
function planTaskLink(chapter: number | null): string {
  return handoutLink(planResult.value?.video.id || planVideoId.value, chapter)
}

watch(tab, (t) => {
  if (t === 'plan' && !selectedVideo.value) selectedVideo.value = readyVideos.value[0]?.id || ''
})
onMounted(loadVideos)
</script>

<template>
  <main class="assistant-page">
    <div class="assistant-wrap">
      <header class="assistant-hero">
        <p class="hero-kicker">TimeSeek 知识时光机 · AI 助教</p>
        <h1>不是让大模型自由发挥，<br />而是让五个角色围着证据开会。</h1>
        <p class="hero-sub">
          答疑评议 / 学习计划　·　本地离线　·　不接外部大模型　·　每条结论都能回到原片或配套讲义
        </p>
        <div class="policy-bar">
          <Icon name="shield-check" :size="15" />
          <span>
            本地规则多智能体：检索员、课程助教、事实核查员、学习规划师、评议主席；回答只摘录/引用视频原文，无充分证据就拒答或只给线索。
          </span>
        </div>
      </header>

      <div class="assistant-tabs" role="tablist" aria-label="AI 助教模式">
        <button
          type="button"
          role="tab"
          class="assistant-tab"
          :class="{ 'is-active': tab === 'qa' }"
          :aria-selected="tab === 'qa'"
          @click="switchTab('qa')"
        >
          <span class="tab-no">01</span>
          <span class="tab-copy"><b>答疑评议</b><small>回答同学问题 · 可附同学回答一起评</small></span>
        </button>
        <button
          type="button"
          role="tab"
          class="assistant-tab"
          :class="{ 'is-active': tab === 'plan' }"
          :aria-selected="tab === 'plan'"
          @click="switchTab('plan')"
        >
          <span class="tab-no">02</span>
          <span class="tab-copy"><b>学习计划</b><small>N 天速成 · 按课件页与老师原话排</small></span>
        </button>
      </div>

      <p v-if="videoLoadError" class="banner-error">
        <Icon name="alert-circle" :size="15" /> 视频库载入失败：{{ videoLoadError }}
        <button type="button" class="text-btn" @click="loadVideos">重试</button>
      </p>

      <div class="context-bar">
        <label for="assistant-video" class="context-label">学习视频</label>
        <select id="assistant-video" v-model="selectedVideo" class="select">
          <option v-if="tab === 'qa'" value="">全部已就绪视频（按最佳证据回答）</option>
          <option v-for="v in readyVideos" :key="v.id" :value="v.id">{{ v.name }}</option>
        </select>
        <span class="context-note">
          {{ tab === 'qa' ? `当前检索范围：${selectedLabel}` : '学习计划按单个视频的课件页 / 老师原话编排' }}
        </span>
      </div>

      <!-- ================= 答疑评议 ================= -->
      <template v-if="tab === 'qa'">
        <section class="panel form-panel" aria-label="答疑评议输入">
          <div class="panel-head">
            <span class="panel-step">Q</span>
            <div>
              <h2>问一个同学会问的问题</h2>
              <p>可附上“同学的回答”，让智能体顺便评议这份回答有没有依据。</p>
            </div>
          </div>
          <div class="example-row">
            <span class="example-label">试试：</span>
            <button
              v-for="ex in examples"
              :key="ex"
              type="button"
              class="example-chip"
              @click="chooseExample(ex)"
            >
              {{ ex }}
            </button>
          </div>
          <label class="field">
            <span class="field-label">问题 <em>{{ query.length }}/200</em></span>
            <textarea
              v-model="query"
              class="textarea"
              rows="3"
              maxlength="200"
              placeholder="例如：Early Stopping 是什么？ / 为什么训练效果变好，换一批数据反而差了？"
              @keydown.ctrl.enter="submitQA"
            ></textarea>
          </label>
          <div class="qa-form-grid">
            <label class="field">
              <span class="field-label">同学的回答（可选，≤2000 字）<em>填了就会出现“对同学回答的评议”</em></span>
              <textarea
                v-model="studentAnswer"
                class="textarea"
                rows="4"
                maxlength="2000"
                placeholder="把同学的回答贴进来，例如：早停就是 Early Stopping，耐心值是 5，连续 5 轮没有改善就停下来……"
              ></textarea>
            </label>
            <div class="qa-side">
              <label class="field">
                <span class="field-label">检索模式</span>
                <select v-model="mode" class="select">
                  <option value="fusion">语音 + 画面 fusion（默认）</option>
                  <option value="asr">仅语音 asr</option>
                  <option value="ocr">仅画面 ocr</option>
                  <option value="keyword">关键词 keyword</option>
                </select>
              </label>
              <div class="side-note">
                <b>无答案会怎样？</b>
                <p>检索不到充分证据时，助教不编答案；只展示最接近的线索（如果有），并说明为什么不能确定。</p>
              </div>
            </div>
          </div>
          <div class="form-foot">
            <button type="button" class="btn btn-primary" :disabled="qaLoading" @click="submitQA">
              <span v-if="qaLoading" class="spinner" aria-hidden="true"></span>
              <Icon v-else name="sparkles" :size="16" />
              {{ qaLoading ? '正在评议…' : '让 5 个智能体评议' }}
            </button>
            <span class="form-hint">Ctrl + Enter 也可提交　·　本页不调用任何外部服务</span>
          </div>
          <p v-if="qaError" class="form-error"><Icon name="alert-circle" :size="14" />{{ qaError }}</p>
        </section>

        <section v-if="qaResult" class="result-area" aria-live="polite">
          <div class="verdict-banner" :class="`tone-${qaResult.final.tone}`">
            <div>
              <p class="verdict-kicker">评议结论 · {{ qaResult.generated_label }}</p>
              <h2>{{ qaResult.final.verdict_label }}</h2>
            </div>
            <span class="verdict-seal">5 AGENTS</span>
          </div>

          <section class="answer-block">
            <div class="block-head">
              <h3>多智能体参考回答 <small>只摘录原文 · 不含生成式补写</small></h3>
              <span class="generated-note">本地规则 · 可复现</span>
            </div>
            <pre class="answer-text">{{ qaResult.final.answer }}</pre>
            <p class="answer-disclaimer">
              相似度只用于排序，不是正确概率；请点击下方证据卡或到原片核对。{{ qaResult.caveats.join(' ') }}
            </p>
          </section>

          <section
            v-if="qaResult.student_review"
            class="review-block"
            :class="studentTone(qaResult.student_review)"
          >
            <div class="review-head">
              <div>
                <p class="verdict-kicker">对“同学回答”的评议</p>
                <h3>{{ qaResult.student_review.verdict_label }}</h3>
              </div>
              <div class="review-metrics">
                <span>原文覆盖 <b>{{ qaResult.student_review.coverage }}%</b></span>
                <span>问题相关 <b>{{ qaResult.student_review.question_recall }}%</b></span>
                <span>引用时间/页码 <b>{{ qaResult.student_review.has_citation ? '有' : '无' }}</b></span>
              </div>
            </div>
            <p class="review-summary">{{ qaResult.student_review.summary }}</p>
            <div class="review-lists">
              <div v-if="qaResult.student_review.missing_clauses.length">
                <b>还没覆盖的证据要点：</b>
                <ul>
                  <li v-for="(m, i) in qaResult.student_review.missing_clauses" :key="i">{{ m }}</li>
                </ul>
              </div>
              <div v-if="qaResult.student_review.unsupported_terms.length">
                <b>证据里没出现的术语：</b>
                <span class="unsupported-term" v-for="t in qaResult.student_review.unsupported_terms" :key="t">{{ t }}</span>
              </div>
            </div>
          </section>

          <section class="next-step">
            <div>
              <p class="verdict-kicker">下一步学习建议 · 学习规划师</p>
              <p class="next-text">{{ qaResult.final.next_step.text }}</p>
            </div>
            <div class="next-actions">
              <router-link
                v-if="qaResult.final.next_step.chapter"
                :to="handoutForNext(qaResult.final.next_step)"
                class="btn btn-primary btn-sm"
              >
                <Icon name="list" :size="14" /> 打开配套讲义第 {{ qaResult.final.next_step.chapter }} 章
              </router-link>
              <router-link
                v-if="qaResult.evidence.length"
                :to="watchSearchLink(qaResult.evidence[0].video_id, qaResult.query)"
                class="btn btn-secondary btn-sm"
              >
                <Icon name="search" :size="14" /> 回工作台看原片
              </router-link>
            </div>
          </section>

          <section v-if="qaResult.evidence.length" class="evidence-area">
            <div class="block-head">
              <h3>证据卡 <small>{{ qaResult.evidence.length }} 条候选 · 点时间可回原片</small></h3>
              <span class="generated-note">{{ qaResult.mode_used }} 模式</span>
            </div>
            <div class="evidence-grid">
              <article v-for="(e, ei) in qaResult.evidence" :key="e.evidence_id" class="evidence-item" :class="ei === 0 ? `status-${e.status}` : 'status-candidate'">
                <div class="evidence-top">
                  <span class="evidence-id">{{ e.evidence_id }}</span>
                  <span class="evidence-time">{{ e.time }}</span>
                  <span class="evidence-src">{{ e.source === 'ocr' ? '画面 OCR' : '语音 ASR' }}</span>
                  <span class="evidence-status">{{ ei === 0 ? (e.status === 'ok' ? '证据充分' : e.status === 'weak' ? '弱证据' : '空') : '候选' }}</span>
                  <span class="evidence-score">{{ e.score.toFixed(3) }}</span>
                </div>
                <p class="evidence-video">{{ e.video_name }} · {{ e.time_range }}</p>
                <p class="evidence-text">{{ e.text }}</p>
                <p v-if="e.companion" class="evidence-companion"><b>同窗{{ e.companion_label }}：</b>{{ e.companion }}</p>
                <div class="evidence-links">
                  <router-link :to="evidenceLink(e, qaResult.query)" class="evidence-link">回工作台看原片 →</router-link>
                  <router-link :to="handoutLink(e.video_id)" class="evidence-link">打开该视频的配套讲义 →</router-link>
                </div>
              </article>
            </div>
            <p v-if="qaResult.per_video.length > 1" class="per-video-note">
              检索范围：{{ qaResult.per_video.map((p) => `${p.name}（${p.status}，${p.hits} 条）`).join('；') }}
            </p>
          </section>

          <AgentPanel :agents="qaResult.agents" :consensus="qaResult.consensus" :dissent="qaResult.dissent" />
          <p class="policy-foot">{{ qaResult.policy }}</p>
        </section>
      </template>

      <!-- ================= 学习计划 ================= -->
      <template v-else>
        <section class="panel form-panel" aria-label="学习计划输入">
          <div class="panel-head">
            <span class="panel-step">P</span>
            <div>
              <h2>把一门课，拆成每天能完成的小任务</h2>
              <p>按视频的课件页与老师原话排计划；每个任务都能回到讲义章节或原片时间段。</p>
            </div>
          </div>
          <div class="plan-form-grid">
            <label class="field">
              <span class="field-label">距离考试还有几天</span>
              <input v-model.number="dayCount" class="input" type="number" min="1" max="30" step="1" />
            </label>
            <label class="field">
              <span class="field-label">每天可学多少分钟</span>
              <input v-model.number="minutesPerDay" class="input" type="number" min="10" max="240" step="5" />
            </label>
            <label class="field">
              <span class="field-label">学习目标（可选）</span>
              <input v-model="goal" class="input" type="text" maxlength="80" placeholder="期末速成" />
            </label>
          </div>
          <div class="plan-note">
            <Icon name="info" :size="14" />
            <span>计划按视频页数、原片时长与内容量自动估算，<b>不是教师官方安排</b>，也不猜测考试范围；可按自己的考试范围与作息调整数字后重新生成。</span>
          </div>
          <div class="form-foot">
            <button type="button" class="btn btn-primary" :disabled="planLoading" @click="submitPlan">
              <span v-if="planLoading" class="spinner" aria-hidden="true"></span>
              <Icon v-else name="target" :size="16" />
              {{ planLoading ? '正在安排计划…' : `生成 ${Math.max(1, Number(dayCount) || 0)} 天学习计划` }}
            </button>
            <span class="form-hint">覆盖检查 · 预算检查 · 每章配原片时间段与自测</span>
          </div>
          <p v-if="planError" class="form-error"><Icon name="alert-circle" :size="14" />{{ planError }}</p>
        </section>

        <section v-if="planResult" class="result-area" aria-live="polite">
          <div class="verdict-banner" :class="`tone-${planResult.final.tone}`">
            <div>
              <p class="verdict-kicker">评议结论 · {{ planResult.generated_label }}</p>
              <h2>{{ planResult.final.verdict_label }}</h2>
              <p class="verdict-sub">{{ planResult.final.summary }}</p>
            </div>
            <span class="verdict-seal">5 AGENTS</span>
          </div>

          <div class="plan-stats">
            <div><b>{{ planResult.final.budget_minutes }}</b><span>分钟预算</span></div>
            <div><b>{{ planResult.final.total_estimated_minutes }}</b><span>分钟预计</span></div>
            <div><b>{{ planResult.final.chapters }}</b><span>章 · 全部覆盖</span></div>
            <div><b>{{ planResult.final.self_test_total }}</b><span>道配套自测</span></div>
            <div><b>{{ planResult.goal }}</b><span>学习目标</span></div>
          </div>

          <div class="schedule">
            <article v-for="day in planResult.schedule" :key="day.day" class="day-card" :class="{ 'is-review': day.kind === 'review' }">
              <div class="day-head">
                <span class="day-no">DAY {{ String(day.day).padStart(2, '0') }}</span>
                <h3>{{ day.title }}</h3>
                <span class="day-min">{{ day.minutes }} 分钟</span>
              </div>
              <div class="task-list">
                <div v-for="(task, ti) in day.tasks" :key="ti" class="plan-task">
                  <div class="task-head">
                    <span v-if="task.chapter" class="task-chapter">第 {{ task.chapter }} 章</span>
                    <span v-else class="task-chapter is-review">复盘</span>
                    <h4>{{ task.title }}</h4>
                    <span class="task-time"><Icon name="clock" :size="12" /> {{ task.time_range }} · 约 {{ task.est_minutes }} 分钟</span>
                  </div>
                  <ul class="task-actions">
                    <li v-for="(act, ai) in task.actions" :key="ai">{{ act }}</li>
                  </ul>
                  <div v-if="task.self_test.length" class="task-tests">
                    <span class="tests-label">配套自测</span>
                    <router-link
                      v-for="q in task.self_test"
                      :key="q.id"
                      :to="watchSearchLink(planResult.video.id, q.query)"
                      class="test-chip"
                      :title="`去工作台搜索并回看：${q.query}`"
                    >
                      {{ q.id }} · {{ q.query }}
                    </router-link>
                  </div>
                  <div class="task-links">
                    <router-link :to="planTaskLink(task.chapter)" class="task-link">
                      <Icon name="list" :size="12" /> {{ task.chapter ? `读讲义第 ${task.chapter} 章` : '打开配套讲义' }}
                    </router-link>
                    <router-link :to="watchLink(planResult.video.id)" class="task-link">
                      <Icon name="play" :size="12" /> 回工作台看原片
                    </router-link>
                  </div>
                </div>
              </div>
              <p class="checkpoint"><b>当日检查点</b>　{{ day.checkpoint }}</p>
            </article>
          </div>

          <AgentPanel :agents="planResult.agents" :consensus="planResult.consensus" :dissent="planResult.dissent" />
          <div class="plan-caveats">
            <b>使用说明</b>
            <ul>
              <li v-for="(c, i) in planResult.caveats" :key="i">{{ c }}</li>
            </ul>
          </div>
          <p class="policy-foot">{{ planResult.policy }}</p>
        </section>
      </template>
    </div>
  </main>
</template>

<style scoped>
.assistant-page { padding: 26px 24px 60px; }
.assistant-wrap { max-width: 1240px; margin: 0 auto; }
.assistant-hero { padding: 6px 4px 18px; }
.hero-kicker { color: var(--primary); font-size: 11px; font-weight: 700; letter-spacing: 0.1em; }
.assistant-hero h1 { font-family: var(--font-display); font-size: clamp(27px, 3.4vw, 43px); line-height: 1.24; margin: 10px 0 10px; letter-spacing: -0.02em; }
.hero-sub { color: var(--muted); font-size: 13px; line-height: 1.7; }
.policy-bar { display: flex; align-items: flex-start; gap: 7px; margin-top: 13px; padding: 8px 12px; background: var(--surface-2); border: 1px solid var(--border); border-left: 3px solid var(--primary); color: var(--ink-2); font-size: 11.8px; line-height: 1.65; max-width: 960px; }
.policy-bar .app-icon { color: var(--primary); flex: none; margin-top: 2px; }

.assistant-tabs { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin: 8px 0 12px; }
.assistant-tab { display: flex; align-items: center; gap: 11px; text-align: left; padding: 11px 16px; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-md); cursor: pointer; color: var(--ink-2); transition: border-color 0.16s ease, background 0.16s ease, box-shadow 0.16s ease; }
.assistant-tab:hover { border-color: var(--primary-border); }
.assistant-tab.is-active { border-color: var(--primary); background: var(--primary-soft); box-shadow: var(--shadow-xs); }
.tab-no { font-family: var(--font-serif-num); color: var(--primary); font-size: 22px; line-height: 1; }
.tab-copy { display: flex; flex-direction: column; gap: 1px; }
.tab-copy b { font-size: 14px; color: var(--ink); }
.tab-copy small { font-size: 11px; color: var(--muted); }

.context-bar { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; padding: 9px 12px; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-md); margin-bottom: 12px; font-size: 12px; }
.context-label { font-weight: 700; color: var(--ink-2); }
.context-note { color: var(--muted); font-size: 11.5px; }
.select, .input, .textarea { font-family: inherit; font-size: 13px; color: var(--ink); background: #fff; border: 1px solid var(--border-strong); border-radius: 7px; padding: 7px 9px; outline: none; }
.select:focus, .input:focus, .textarea:focus { border-color: var(--primary); box-shadow: 0 0 0 3px rgba(181, 69, 44, 0.1); }
.context-bar .select { max-width: 460px; min-width: 220px; }
.textarea { width: 100%; resize: vertical; line-height: 1.65; }
.input { width: 100%; }

.panel { background: var(--surface); border: 1px solid var(--border); padding: 20px 22px 18px; box-shadow: var(--shadow-xs); }
.form-panel { margin-bottom: 18px; }
.panel-head { display: flex; gap: 11px; align-items: flex-start; margin-bottom: 12px; }
.panel-step { flex: none; display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 50%; background: var(--primary); color: #fff; font-family: var(--font-serif-num); font-size: 14px; margin-top: 1px; }
.panel-head h2 { font-family: var(--font-display); font-size: 22px; line-height: 1.3; }
.panel-head p { font-size: 11.8px; color: var(--muted); margin-top: 3px; }
.example-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 11px; }
.example-label { font-size: 11px; color: var(--muted); }
.example-chip { border: 1px solid var(--border); background: var(--surface-2); color: var(--ink-2); border-radius: 999px; padding: 3px 10px; font-size: 11.5px; cursor: pointer; }
.example-chip:hover { border-color: var(--primary-border); color: var(--primary-strong); background: var(--primary-soft); }
.field { display: flex; flex-direction: column; gap: 5px; margin-bottom: 11px; }
.field-label { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; font-size: 12px; font-weight: 700; color: var(--ink-2); }
.field-label em { font-weight: 400; font-style: normal; color: var(--muted-2); font-size: 10.5px; }
.field-label > em:first-child { margin-left: auto; font-family: var(--font-mono); }
.qa-form-grid { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(230px, 0.65fr); gap: 16px; align-items: start; }
.qa-side { padding-top: 22px; }
.side-note { background: var(--surface-2); border-left: 2px solid var(--border-strong); padding: 8px 10px; margin-top: 10px; }
.side-note b { font-size: 11.5px; color: var(--ink-2); }
.side-note p { font-size: 10.8px; line-height: 1.65; color: var(--muted); margin-top: 2px; }
.plan-form-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 13px; }
.plan-note { display: flex; align-items: flex-start; gap: 6px; background: var(--surface-2); padding: 8px 10px; color: var(--muted); font-size: 11.3px; line-height: 1.6; margin-top: 2px; }
.plan-note .app-icon { color: var(--muted); flex: none; margin-top: 2px; }
.form-foot { display: flex; align-items: center; gap: 11px; flex-wrap: wrap; margin-top: 13px; }
.form-hint { font-size: 11px; color: var(--muted-2); }
.form-error { display: flex; align-items: center; gap: 5px; color: var(--danger); font-size: 12px; margin-top: 8px; }
.banner-error { display: flex; gap: 6px; align-items: center; padding: 9px 12px; background: var(--danger-soft); border: 1px solid var(--danger-border); color: var(--danger); font-size: 12.5px; margin-bottom: 10px; }
.text-btn { border: none; background: none; color: var(--primary); text-decoration: underline; cursor: pointer; font-size: inherit; padding: 0 3px; }

.result-area { margin-top: 16px; }
.verdict-banner { display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 17px 20px; border: 1px solid var(--border); border-left: 5px solid var(--muted-2); background: var(--surface); }
.verdict-banner.tone-good { border-left-color: var(--ok); background: linear-gradient(90deg, var(--ok-soft), var(--surface) 62%); }
.verdict-banner.tone-warn { border-left-color: var(--warn); background: linear-gradient(90deg, var(--warn-soft), var(--surface) 62%); }
.verdict-banner.tone-bad { border-left-color: var(--danger); background: linear-gradient(90deg, var(--danger-soft), var(--surface) 62%); }
.verdict-kicker { font-size: 10px; font-weight: 700; letter-spacing: 0.08em; color: var(--muted); }
.verdict-banner h2 { font-family: var(--font-display); font-size: clamp(24px, 2.6vw, 32px); margin-top: 3px; }
.verdict-sub { color: var(--ink-2); font-size: 12px; margin-top: 4px; line-height: 1.6; }
.verdict-seal { flex: none; border: 1px solid var(--border-strong); color: var(--muted); padding: 5px 9px; font-family: var(--font-mono); font-size: 10px; letter-spacing: 0.08em; transform: rotate(-2deg); background: #fffdf8; }

.answer-block { background: var(--surface); border: 1px solid var(--border); padding: 18px 20px 14px; margin-top: 12px; }
.block-head { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 8px; }
.block-head h3 { font-size: 13.5px; color: var(--primary); }
.block-head h3 small { font-weight: 400; color: var(--muted); font-size: 10.5px; margin-left: 7px; }
.generated-note { font-size: 10px; color: var(--muted-2); font-family: var(--font-mono); }
.answer-text { font-family: inherit; font-size: 14px; line-height: 1.85; white-space: pre-wrap; overflow-wrap: anywhere; color: var(--ink); margin: 0; padding: 12px 14px; background: var(--surface-2); border-left: 3px solid var(--primary); }
.answer-disclaimer { font-size: 10.8px; line-height: 1.65; color: var(--muted); margin-top: 8px; }

.review-block { margin-top: 12px; border: 1px solid var(--border); border-left: 4px solid var(--border-strong); background: var(--surface); padding: 15px 18px; }
.review-block.tone-good { border-left-color: var(--ok); }
.review-block.tone-warn { border-left-color: var(--warn); }
.review-block.tone-bad { border-left-color: var(--danger); }
.review-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.review-head h3 { font-family: var(--font-display); font-size: 22px; margin-top: 2px; }
.review-metrics { display: flex; flex-wrap: wrap; gap: 6px; }
.review-metrics span { background: var(--surface-2); border: 1px solid var(--border); border-radius: 999px; padding: 3px 9px; font-size: 10.8px; color: var(--muted); }
.review-metrics b { color: var(--ink); }
.review-summary { font-size: 12.5px; line-height: 1.7; color: var(--ink-2); margin-top: 8px; }
.review-lists { display: flex; flex-direction: column; gap: 6px; margin-top: 8px; font-size: 11.5px; color: var(--muted); }
.review-lists b { color: var(--ink-2); }
.review-lists ul { margin-top: 2px; display: flex; flex-direction: column; gap: 2px; }
.review-lists li { padding-left: 11px; position: relative; line-height: 1.55; }
.review-lists li::before { content: '·'; position: absolute; left: 0; color: var(--primary); }
.unsupported-term { display: inline-block; margin: 3px 5px 0 0; padding: 1px 6px; background: var(--danger-soft); color: var(--danger); border: 1px solid var(--danger-border); font-size: 10.8px; border-radius: 4px; }

.next-step { display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap; margin-top: 12px; padding: 12px 16px; background: var(--surface-2); border: 1px dashed var(--border-strong); }
.next-text { font-size: 12.5px; line-height: 1.65; color: var(--ink-2); margin-top: 3px; }
.next-actions { display: flex; gap: 7px; flex-wrap: wrap; }

.evidence-area { margin-top: 14px; }
.evidence-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.evidence-item { background: var(--surface); border: 1px solid var(--border); border-top: 3px solid var(--border-strong); padding: 11px 13px; min-width: 0; }
.evidence-item.status-ok { border-top-color: var(--ok); }
.evidence-item.status-weak { border-top-color: var(--warn); }
.evidence-top { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; font-size: 10.5px; }
.evidence-id { font-family: var(--font-mono); color: var(--primary); font-weight: 700; }
.evidence-time { font-family: var(--font-mono); color: var(--ink); font-weight: 700; }
.evidence-src { background: var(--evidence-soft); color: var(--evidence-strong); border-radius: 4px; padding: 1px 5px; }
.evidence-status { color: var(--muted); }
.evidence-score { margin-left: auto; font-family: var(--font-mono); color: var(--muted); }
.evidence-video { font-size: 10.5px; color: var(--muted); margin-top: 4px; }
.evidence-text { font-size: 12.2px; line-height: 1.68; color: var(--ink); margin-top: 5px; white-space: pre-wrap; overflow-wrap: anywhere; }
.evidence-companion { font-size: 11px; line-height: 1.6; color: var(--muted); margin-top: 5px; padding-top: 5px; border-top: 1px dashed var(--border); }
.evidence-links { display: flex; flex-wrap: wrap; gap: 5px 12px; margin-top: 6px; }
.evidence-link { font-size: 11px; color: var(--primary); font-weight: 600; }
.per-video-note { font-size: 10.5px; color: var(--muted); margin-top: 8px; line-height: 1.6; }
.policy-foot { font-size: 10.5px; line-height: 1.65; color: var(--muted-2); margin-top: 12px; }

.plan-stats { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.plan-stats div { flex: 1; min-width: 120px; background: var(--surface); border: 1px solid var(--border); padding: 9px 11px; }
.plan-stats b { display: block; font-family: var(--font-serif-num); font-size: 23px; color: var(--ink); font-weight: 400; line-height: 1.2; overflow-wrap: anywhere; }
.plan-stats span { font-size: 10.8px; color: var(--muted); }
.schedule { display: flex; flex-direction: column; gap: 10px; margin-top: 12px; }
.day-card { background: var(--surface); border: 1px solid var(--border); padding: 13px 16px; }
.day-card.is-review { background: var(--surface-2); border-style: dashed; }
.day-head { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; padding-bottom: 7px; border-bottom: 1px solid var(--border); }
.day-no { font-family: var(--font-mono); font-size: 10.5px; color: var(--primary); font-weight: 700; letter-spacing: 0.06em; }
.day-head h3 { font-size: 15px; color: var(--ink); }
.day-min { margin-left: auto; font-family: var(--font-mono); font-size: 10.5px; color: var(--muted); }
.task-list { display: flex; flex-direction: column; gap: 9px; margin-top: 8px; }
.plan-task { border-left: 2px solid var(--border); padding-left: 11px; }
.task-head { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.task-chapter { font-size: 10.5px; color: var(--primary); font-weight: 700; }
.task-chapter.is-review { color: var(--muted); }
.task-head h4 { font-size: 12.8px; color: var(--ink); }
.task-time { margin-left: auto; font-family: var(--font-mono); font-size: 10.2px; color: var(--muted); white-space: nowrap; }
.task-actions { margin-top: 3px; display: flex; flex-direction: column; gap: 1px; }
.task-actions li { font-size: 11.4px; line-height: 1.6; color: var(--ink-2); padding-left: 10px; position: relative; }
.task-actions li::before { content: '·'; position: absolute; left: 0; color: var(--primary); }
.task-tests { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; margin-top: 5px; }
.tests-label { font-size: 10px; color: var(--muted); margin-right: 2px; }
.test-chip { font-size: 10.5px; color: var(--ink-2); background: var(--surface-2); border: 1px solid var(--border); border-radius: 4px; padding: 2px 6px; }
.test-chip:hover { border-color: var(--primary-border); color: var(--primary-strong); }
.task-links { display: flex; flex-wrap: wrap; gap: 4px 12px; margin-top: 5px; }
.task-link { display: inline-flex; align-items: center; gap: 3px; font-size: 10.8px; color: var(--primary); font-weight: 600; }
.checkpoint { font-size: 11px; line-height: 1.6; color: var(--muted); margin-top: 8px; padding-top: 6px; border-top: 1px dashed var(--border); }
.checkpoint b { color: var(--ink-2); }
.plan-caveats { margin-top: 12px; background: var(--surface-2); border: 1px solid var(--border); padding: 10px 13px; font-size: 11px; line-height: 1.65; color: var(--muted); }
.plan-caveats b { color: var(--ink-2); font-size: 11.5px; }
.plan-caveats ul { margin-top: 3px; display: flex; flex-direction: column; gap: 2px; }
.plan-caveats li { padding-left: 10px; position: relative; }
.plan-caveats li::before { content: '·'; position: absolute; left: 0; color: var(--primary); }

@media (max-width: 900px) {
  .assistant-page { padding: 16px 13px 40px; }
  .qa-form-grid { grid-template-columns: minmax(0, 1fr); }
  .qa-side { padding-top: 0; }
  .plan-form-grid { grid-template-columns: minmax(0, 1fr); }
  .evidence-grid { grid-template-columns: minmax(0, 1fr); }
  .assistant-tabs { grid-template-columns: minmax(0, 1fr); }
  .context-bar .select { max-width: 100%; flex: 1; }
  .verdict-seal { display: none; }
  .task-time { margin-left: 0; }
}
@media (max-width: 560px) {
  .plan-stats div { min-width: 44%; }
  .panel { padding: 15px 13px; }
  .answer-text { font-size: 13px; padding: 10px; }
}
</style>
