<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { errorInfo, generatePracticeExtension, getPractice } from '../api'
import type { PracticeQuestion, PracticeResponse, PracticeSection } from '../types'
import Icon from './Icon.vue'

/**
 * 知识点闯关：按讲义章节一关一关过。
 * 基础题由本地规则从课件原文生成；一次全对才算过关。
 * 进阶题可选，由外接大模型 API 生成，需要联网，永远不作为过关条件。
 */
type Step = 'map' | 'intro' | 'quiz' | 'retry' | 'passed' | 'extension'

const props = defineProps<{ videoId: string }>()

const loading = ref(true)
const error = ref('')
const data = ref<PracticeResponse | null>(null)
const sections = ref<PracticeSection[]>([])
const passed = ref<number[]>([])
const step = ref<Step>('map')
const activeIndex = ref<number | null>(null)
const reviewMode = ref(false)

const roundNo = ref(1)
const questionIndex = ref(0)
const selected = ref<number | null>(null)
const submitted = ref(false)
const correct = ref(false)
const roundMissed = ref<string[]>([])

const extensionQuestion = ref<PracticeQuestion | null>(null)
const extensionLoading = ref(false)
const extensionError = ref('')
const extensionSelected = ref<number | null>(null)
const extensionSubmitted = ref(false)
const extensionCorrect = ref(false)

let loadController: AbortController | null = null
let extensionController: AbortController | null = null

const extensionModelLabel = computed(() => {
  const requested = extensionQuestion.value?.model || data.value?.extension.model
  const reported = extensionQuestion.value?.reported_model
  return reported && requested && reported !== requested
    ? `${reported}（请求名 ${requested}）`
    : reported || requested
})

const active = computed<PracticeSection | null>(() => {
  if (activeIndex.value === null) return null
  return sections.value.find((s) => s.index === activeIndex.value) || null
})
const currentQuestion = computed<PracticeQuestion | null>(() => active.value?.questions[questionIndex.value] || null)
const isLast = computed(() => !!active.value && questionIndex.value === active.value.questions.length - 1)
const currentSection = computed<PracticeSection | null>(() => sections.value.find((s) => !isPassed(s.index)) || null)
const allPassed = computed(() => sections.value.length > 0 && !currentSection.value)
const progressPct = computed(() => (sections.value.length ? Math.round((passed.value.length / sections.value.length) * 100) : 0))
const nextSection = computed<PracticeSection | null>(() => {
  if (!active.value) return null
  const i = sections.value.findIndex((s) => s.index === active.value?.index)
  return i >= 0 ? sections.value[i + 1] || null : null
})

function storageKey(): string {
  return `timeseek.practice.v1.${props.videoId}`
}

function readProgress(): number[] {
  try {
    const raw = JSON.parse(localStorage.getItem(storageKey()) || '[]')
    if (!Array.isArray(raw)) return []
    const valid = new Set(sections.value.map((s) => s.index))
    return [...new Set(raw.map(Number).filter((n) => Number.isFinite(n) && valid.has(n)))]
  } catch {
    return []
  }
}

function saveProgress(): void {
  try {
    localStorage.setItem(storageKey(), JSON.stringify(passed.value))
  } catch {
    /* 隐私模式/无 localStorage 时只影响记住进度，不影响答题 */
  }
}

function isPassed(index: number): boolean {
  return passed.value.includes(index)
}

function isUnlocked(index: number): boolean {
  return isPassed(index) || currentSection.value?.index === index
}

function stateText(section: PracticeSection): string {
  if (isPassed(section.index)) return '已过关'
  if (currentSection.value?.index === section.index) return '当前'
  return '未解锁'
}

function optionKey(i: number, type: PracticeQuestion['type']): string {
  if (type === 'judge') return i === 0 ? '✓' : '✕'
  return String.fromCharCode(65 + i)
}

function watchAt(section: PracticeSection): string {
  return `/watch/${encodeURIComponent(props.videoId)}?t=${Math.max(0, Math.round(section.start_ms))}&from=practice`
}

function scrollToPracticeTop(): void {
  // 一直停在页首时不用动；从很长的章节列表下方开始/返回时才把学习区带回视口。
  if (window.scrollY < 50) return
  const el = document.querySelector('.practice')
  const top = el ? el.getBoundingClientRect().top + window.scrollY - 78 : 0
  window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' })
}

function resetSectionState(): void {
  // A late reply belongs to the section we left, even if the user opens it again.
  extensionController?.abort()
  extensionController = null
  extensionLoading.value = false
  roundNo.value = 1
  questionIndex.value = 0
  selected.value = null
  submitted.value = false
  correct.value = false
  roundMissed.value = []
  extensionQuestion.value = null
  extensionError.value = ''
  extensionSelected.value = null
  extensionSubmitted.value = false
  extensionCorrect.value = false
}

function backToMap(): void {
  step.value = 'map'
  activeIndex.value = null
  reviewMode.value = false
  resetSectionState()
  void nextTick(scrollToPracticeTop)
}

function openSection(section: PracticeSection): void {
  if (!isUnlocked(section.index)) return
  activeIndex.value = section.index
  reviewMode.value = isPassed(section.index)
  resetSectionState()
  step.value = 'intro'
  void nextTick(scrollToPracticeTop)
}

function startRound(): void {
  if (!active.value?.questions.length) return
  roundNo.value = 1
  questionIndex.value = 0
  selected.value = null
  submitted.value = false
  correct.value = false
  roundMissed.value = []
  step.value = 'quiz'
  void nextTick(scrollToPracticeTop)
}

function submitAnswer(): void {
  const q = currentQuestion.value
  if (!q || selected.value === null || submitted.value) return
  submitted.value = true
  correct.value = selected.value === q.answer
  if (!correct.value && !roundMissed.value.includes(q.id)) roundMissed.value.push(q.id)
}

function retryQuestion(): void {
  selected.value = null
  submitted.value = false
  correct.value = false
}

function advance(): void {
  if (!correct.value) return
  if (isLast.value) {
    finishRound()
    return
  }
  questionIndex.value += 1
  selected.value = null
  submitted.value = false
  correct.value = false
}

function finishRound(): void {
  if (!active.value) return
  if (reviewMode.value) {
    step.value = 'passed'
    void nextTick(scrollToPracticeTop)
    return
  }
  if (roundMissed.value.length) {
    step.value = 'retry'
    void nextTick(scrollToPracticeTop)
    return
  }
  if (!passed.value.includes(active.value.index)) {
    passed.value = [...passed.value, active.value.index]
    saveProgress()
  }
  step.value = 'passed'
  void nextTick(scrollToPracticeTop)
}

function retryRound(): void {
  roundNo.value += 1
  questionIndex.value = 0
  selected.value = null
  submitted.value = false
  correct.value = false
  roundMissed.value = []
  step.value = 'quiz'
  void nextTick(scrollToPracticeTop)
}

function reviewPoints(): void {
  step.value = 'intro'
  void nextTick(scrollToPracticeTop)
}

function backToPassed(): void {
  extensionQuestion.value = null
  extensionSelected.value = null
  extensionSubmitted.value = false
  extensionCorrect.value = false
  step.value = 'passed'
  void nextTick(scrollToPracticeTop)
}

function resetProgress(): void {
  if (!window.confirm('清空这个视频的闯关进度，从第 1 章重新开始？')) return
  passed.value = []
  saveProgress()
  backToMap()
}

async function startExtension(): Promise<void> {
  if (!active.value || extensionLoading.value || data.value?.extension.configured === false) return
  const controller = new AbortController()
  extensionController = controller
  extensionLoading.value = true
  extensionError.value = ''
  try {
    const q = await generatePracticeExtension(props.videoId, active.value.index, controller.signal)
    if (controller.signal.aborted) return
    extensionQuestion.value = q
    extensionSelected.value = null
    extensionSubmitted.value = false
    extensionCorrect.value = false
    step.value = 'extension'
    void nextTick(scrollToPracticeTop)
  } catch (err) {
    if (controller.signal.aborted) return
    extensionError.value = errorInfo(err).message || '进阶题暂时出不来，先做基础题也可以过关。'
  } finally {
    if (extensionController === controller) {
      extensionController = null
      extensionLoading.value = false
    }
  }
}

function submitExtension(): void {
  const q = extensionQuestion.value
  if (!q || extensionSelected.value === null || extensionSubmitted.value) return
  extensionSubmitted.value = true
  extensionCorrect.value = extensionSelected.value === q.answer
}

function retryExtension(): void {
  extensionSelected.value = null
  extensionSubmitted.value = false
  extensionCorrect.value = false
}

async function load(): Promise<void> {
  loadController?.abort()
  const controller = new AbortController()
  loadController = controller
  loading.value = true
  error.value = ''
  data.value = null
  sections.value = []
  passed.value = []
  backToMap()
  if (!props.videoId) {
    loading.value = false
    return
  }
  try {
    const res = await getPractice(props.videoId, controller.signal)
    if (controller.signal.aborted) return
    data.value = res
    // 没有生成出题目的章节不进入闯关地图，避免卡在无题可做的关卡。
    sections.value = (res.sections || []).filter((s) => Array.isArray(s.questions) && s.questions.length > 0)
    passed.value = readProgress()
  } catch (err) {
    if (controller.signal.aborted) return
    if ((err as { name?: string })?.name === 'AbortError') return
    error.value = errorInfo(err).message || '这一讲的闯关题暂时没加载出来。'
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}

watch(
  () => props.videoId,
  () => void load(),
  { immediate: true },
)

onBeforeUnmount(() => {
  loadController?.abort()
  extensionController?.abort()
})
</script>

<template>
  <section class="practice" aria-label="知识点闯关">
    <div v-if="loading" class="practice-state" aria-busy="true">
      <span class="spinner" aria-hidden="true"></span>
      正在整理这一节的知识点…
    </div>

    <div v-else-if="error" class="practice-state is-error">
      <p>{{ error }}</p>
      <button type="button" class="btn btn-primary btn-sm" @click="load">再试一次</button>
    </div>

    <div v-else-if="data && !sections.length" class="practice-state">
      <p>这一讲还没有可用的闯关题。可以先看配套讲义，或去问一句。</p>
    </div>

    <template v-else-if="data">
      <!-- 学习地图 -->
      <template v-if="step === 'map'">
        <header class="map-head">
          <div>
            <p class="kicker">学习地图</p>
            <h2 v-if="!allPassed">一关一关，把这一讲学完</h2>
            <h2 v-else>整本讲义通关了</h2>
            <p class="map-sub">已过关 {{ passed.length }} / {{ sections.length }} 章 · 一次全对才解锁下一章</p>
          </div>
          <button v-if="passed.length" type="button" class="text-btn reset-link" @click="resetProgress">重新开始</button>
        </header>

        <div class="progress-track" role="progressbar" :aria-valuenow="progressPct" aria-valuemin="0" aria-valuemax="100">
          <span :style="{ width: `${progressPct}%` }"></span>
        </div>

        <ol class="section-list">
          <li
            v-for="section in sections"
            :key="section.index"
            class="section-row"
            :class="{
              'is-passed': isPassed(section.index),
              'is-current': currentSection?.index === section.index,
              'is-locked': !isUnlocked(section.index),
            }"
          >
            <span class="section-no" aria-hidden="true">
              <Icon v-if="isPassed(section.index)" name="check" :size="16" />
              <template v-else>{{ String(section.index).padStart(2, '0') }}</template>
            </span>
            <div class="section-main">
              <div class="section-title-line">
                <h3>{{ section.title }}</h3>
                <span class="section-state">{{ stateText(section) }}</span>
              </div>
              <p class="section-meta">
                {{ section.time_range }} · {{ section.knowledge_points.length }} 个知识点 · {{ section.questions.length }} 道基础题
              </p>
            </div>
            <button
              type="button"
              class="section-go"
              :disabled="!isUnlocked(section.index)"
              :aria-label="`${isPassed(section.index) ? '复习' : '开始'}第 ${section.index} 章`"
              @click="openSection(section)"
            >
              {{ isPassed(section.index) ? '复习' : isUnlocked(section.index) ? '开始' : '未解锁' }}
              <Icon v-if="isUnlocked(section.index)" name="arrow-right" :size="14" />
            </button>
          </li>
        </ol>

        <p class="practice-foot">基础题由课件原文生成；答错会先给原文依据，再练一轮。一次全对才算过关。</p>
      </template>

      <!-- 章节知识点 -->
      <template v-else-if="step === 'intro' && active">
        <button type="button" class="back-link" @click="backToMap">
          <Icon name="arrow-left" :size="14" /> 学习地图
        </button>
        <header class="section-head">
          <p class="kicker">第 {{ active.index }} 章{{ reviewMode ? ' · 复习' : '' }}</p>
          <h2>{{ active.title }}</h2>
          <p class="section-sub">{{ active.time_range }} · {{ active.questions.length }} 道基础题</p>
        </header>

        <div class="knowledge-card">
          <p class="card-label">这一节的知识点</p>
          <ol class="point-list">
            <li v-for="(point, i) in active.knowledge_points" :key="i">{{ point }}</li>
          </ol>
          <p class="card-note">以上来自这一节的课件原文，不是课外补充。</p>
        </div>

        <p class="rule-line">一次全对才算过关；答错会先给原文依据，再练一轮。</p>
        <div class="practice-actions">
          <button type="button" class="btn btn-primary" :disabled="!active.questions.length" @click="startRound">
            开始答题 <Icon name="arrow-right" :size="15" />
          </button>
          <router-link :to="watchAt(active)" class="btn btn-ghost">回看原片</router-link>
        </div>
      </template>

      <!-- 基础题 -->
      <template v-else-if="step === 'quiz' && active && currentQuestion">
        <div class="quiz-top">
          <button type="button" class="back-link" @click="backToMap">
            <Icon name="arrow-left" :size="14" /> 学习地图
          </button>
          <span class="quiz-progress">第 {{ roundNo }} 轮 · 第 {{ questionIndex + 1 }} / {{ active.questions.length }} 题</span>
        </div>

        <header class="quiz-head">
          <p class="kicker">第 {{ active.index }} 章 · {{ active.title }}</p>
          <span v-if="roundMissed.length" class="retry-flag">本轮有 {{ roundMissed.length }} 题需重练</span>
        </header>

        <article class="question-card">
          <p class="q-kind">基础题</p>
          <h2 class="question-stem">{{ currentQuestion.stem }}</h2>

          <div class="option-list" :class="{ 'is-judge': currentQuestion.type === 'judge' }">
            <button
              v-for="(option, i) in currentQuestion.options"
              :key="i"
              type="button"
              class="option"
              :class="{
                'is-selected': selected === i,
                'is-correct': submitted && correct && selected === i,
                'is-wrong': submitted && !correct && selected === i,
                'is-dim': submitted && !correct && selected !== i,
              }"
              :disabled="submitted"
              @click="selected = i"
            >
              <span class="option-key">{{ optionKey(i, currentQuestion.type) }}</span>
              <span class="option-text">{{ option }}</span>
            </button>
          </div>

          <div v-if="submitted" class="feedback" :class="correct ? 'is-good' : 'is-bad'" aria-live="polite">
            <div class="feedback-top">
              <Icon :name="correct ? 'check-circle' : 'alert-circle'" :size="18" />
              <strong>{{ correct ? '答对了' : '还不对' }}</strong>
            </div>
            <p v-if="correct" class="feedback-copy">{{ currentQuestion.explain }}</p>
            <p v-else class="feedback-copy">先看原文依据，再试一次。</p>
            <div class="evidence">
              <span class="evidence-label">课件原文</span>
              <p>{{ currentQuestion.basis }}</p>
              <router-link :to="watchAt(active)" class="evidence-link">回看这一段 <span aria-hidden="true">→</span></router-link>
            </div>
          </div>

          <div class="question-actions">
            <button v-if="!submitted" type="button" class="btn btn-primary" :disabled="selected === null" @click="submitAnswer">
              提交答案
            </button>
            <template v-else-if="correct">
              <button type="button" class="btn btn-primary" @click="advance">
                {{ isLast ? '完成本轮' : '下一题' }} <Icon name="arrow-right" :size="15" />
              </button>
            </template>
            <button v-else type="button" class="btn btn-primary" @click="retryQuestion">再试一次</button>
          </div>
        </article>
      </template>

      <!-- 本轮有错，再练一轮 -->
      <template v-else-if="step === 'retry' && active">
        <button type="button" class="back-link" @click="backToMap">
          <Icon name="arrow-left" :size="14" /> 学习地图
        </button>
        <div class="retry-card">
          <p class="kicker">第 {{ active.index }} 章</p>
          <h2>这一轮还没有全对</h2>
          <p class="retry-sub">
            这一轮有 {{ roundMissed.length }} 道基础题没有一次答对。先看一遍原文，再练一轮；<strong>下一轮全部一次答对</strong>，这一章就过关。
          </p>
          <div class="done-actions">
            <button type="button" class="btn btn-primary" @click="retryRound">
              再练一轮 <Icon name="arrow-right" :size="15" />
            </button>
            <button type="button" class="btn btn-ghost" @click="reviewPoints">回看知识点</button>
            <button type="button" class="btn btn-ghost" @click="backToMap">回到地图</button>
          </div>
        </div>
      </template>

      <!-- 过关 -->
      <template v-else-if="step === 'passed' && active">
        <div class="done-card">
          <p class="kicker">第 {{ active.index }} 章{{ reviewMode ? ' · 复习' : '' }}</p>
          <div class="done-mark" aria-hidden="true"><Icon name="check" :size="26" /></div>
          <h2>{{ reviewMode ? '复习完成' : '这一章过关了' }}</h2>
          <p class="done-sub" v-if="!reviewMode">
            {{ allPassed ? '整本讲义全部过关。' : '基础题一次全对，下一章已解锁。' }}
          </p>
          <p class="done-sub" v-else>这一章之前已经过关；复习不影响进度。</p>

          <div class="done-actions">
            <button v-if="!reviewMode && nextSection" type="button" class="btn btn-primary" @click="openSection(nextSection)">
              进入第 {{ nextSection.index }} 章 <Icon name="arrow-right" :size="15" />
            </button>
            <button v-if="!reviewMode && !nextSection" type="button" class="btn btn-primary" @click="backToMap">看看学习地图</button>
            <button type="button" class="btn btn-ghost" @click="backToMap">回到地图</button>
            <button
              v-if="data.extension.enabled"
              type="button"
              class="btn btn-ghost"
              :disabled="extensionLoading || data.extension.configured === false"
              @click="startExtension"
            >
              {{ extensionLoading ? 'AI 正在出题…' : '来一道进阶题' }}
            </button>
          </div>

          <p v-if="data.extension.enabled" class="extension-hint">
            <template v-if="data.extension.configured === false">
              外接 API 还没有配置：在项目根目录的 .env 里填入 API Key 后重启即可；先做基础题也可以过关。
            </template>
            <template v-else>进阶题由外接大模型 API 生成，需要联网，选做，不计入过关；会给出原文依据。</template>
          </p>
          <p v-if="extensionError" class="inline-error" role="alert">{{ extensionError }}</p>
        </div>
      </template>

      <!-- 进阶题（外接大模型 API，选做） -->
      <template v-else-if="step === 'extension' && active && extensionQuestion">
        <div class="quiz-top">
          <button type="button" class="back-link" @click="backToPassed">
            <Icon name="arrow-left" :size="14" /> 第 {{ active.index }} 章过关
          </button>
          <span class="quiz-progress">进阶题 · 选做</span>
        </div>

        <article class="question-card is-extension">
          <div class="ext-head">
            <p class="q-kind is-ext">进阶</p>
            <span class="ext-model">外接 API · {{ extensionModelLabel }}</span>
          </div>
          <h2 class="question-stem">{{ extensionQuestion.stem }}</h2>

          <div class="option-list" :class="{ 'is-judge': extensionQuestion.type === 'judge' }">
            <button
              v-for="(option, i) in extensionQuestion.options"
              :key="i"
              type="button"
              class="option"
              :class="{
                'is-selected': extensionSelected === i,
                'is-correct': extensionSubmitted && extensionCorrect && extensionSelected === i,
                'is-wrong': extensionSubmitted && !extensionCorrect && extensionSelected === i,
                'is-dim': extensionSubmitted && !extensionCorrect && extensionSelected !== i,
              }"
              :disabled="extensionSubmitted"
              @click="extensionSelected = i"
            >
              <span class="option-key">{{ optionKey(i, extensionQuestion.type) }}</span>
              <span class="option-text">{{ option }}</span>
            </button>
          </div>

          <div
            v-if="extensionSubmitted"
            class="feedback"
            :class="extensionCorrect ? 'is-good' : 'is-bad'"
            aria-live="polite"
          >
            <div class="feedback-top">
              <Icon :name="extensionCorrect ? 'check-circle' : 'alert-circle'" :size="18" />
              <strong>{{ extensionCorrect ? '答对了' : '这次没答对' }}</strong>
            </div>
            <p class="feedback-copy">{{ extensionQuestion.explain }}</p>
            <div class="evidence">
              <span class="evidence-label">原文依据</span>
              <p>{{ extensionQuestion.basis }}</p>
              <router-link :to="watchAt(active)" class="evidence-link">回看这一段 <span aria-hidden="true">→</span></router-link>
            </div>
          </div>

          <p class="ext-note">进阶题由外接大模型根据本章知识点生成，可能有偏差；答案以视频原文为准。</p>

          <div class="question-actions">
            <button
              v-if="!extensionSubmitted"
              type="button"
              class="btn btn-primary"
              :disabled="extensionSelected === null"
              @click="submitExtension"
            >
              提交答案
            </button>
            <template v-else-if="extensionCorrect">
              <button v-if="!reviewMode && nextSection" type="button" class="btn btn-primary" @click="openSection(nextSection)">
                进入第 {{ nextSection.index }} 章 <Icon name="arrow-right" :size="15" />
              </button>
              <button type="button" class="btn btn-ghost" @click="backToMap">回到地图</button>
            </template>
            <template v-else>
              <button type="button" class="btn btn-primary" @click="retryExtension">再试一次</button>
              <button type="button" class="btn btn-ghost" @click="backToMap">回到地图</button>
            </template>
          </div>
        </article>
      </template>
    </template>
  </section>
</template>

<style scoped>
.practice { margin-top: 20px; }
.practice-state {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 14px;
  min-height: 260px; padding: 32px 20px; text-align: center; color: var(--muted); font-size: 15px;
  background: var(--surface); border: 1px solid var(--border); border-radius: 18px;
}
.practice-state.is-error { color: var(--danger); }
.kicker { font-size: 11.5px; font-weight: 700; letter-spacing: 0.12em; color: var(--primary); }
.map-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }
.map-head h2, .section-head h2 { font-family: var(--font-display); font-size: clamp(26px, 3.2vw, 35px); line-height: 1.35; margin: 6px 0 7px; }
.map-sub, .section-sub { color: var(--muted); font-size: 13.5px; }
.reset-link { flex: none; margin-top: 4px; font-size: 12.5px; color: var(--muted); }
.reset-link:hover { color: var(--primary); }
.progress-track { height: 5px; margin: 16px 0 18px; background: var(--surface-3); border-radius: 999px; overflow: hidden; }
.progress-track > span { display: block; height: 100%; background: var(--primary); border-radius: inherit; transition: width 0.3s ease; }
.section-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 10px; }
.section-row {
  display: flex; align-items: center; gap: 14px; padding: 16px 18px;
  background: var(--surface); border: 1px solid var(--border); border-radius: 15px;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.section-row.is-current { border-color: var(--primary-border); box-shadow: 0 10px 28px -24px rgba(181, 69, 44, 0.45); }
.section-row.is-locked { background: transparent; border-style: dashed; }
.section-row.is-locked .section-main, .section-row.is-locked .section-no { opacity: 0.55; }
.section-no {
  flex: none; width: 36px; height: 36px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid var(--border-strong); color: var(--muted); font-family: var(--font-serif-num); font-size: 13px;
}
.section-row.is-current .section-no { border-color: var(--ink); color: var(--ink); }
.section-row.is-passed .section-no { background: var(--ink); border-color: var(--ink); color: #fbf8f1; }
.section-main { flex: 1; min-width: 0; }
.section-title-line { display: flex; align-items: baseline; flex-wrap: wrap; gap: 4px 10px; }
.section-title-line h3 { font-family: var(--font-display); font-size: 20px; line-height: 1.4; }
.section-state { font-size: 11.5px; color: var(--muted); }
.section-row.is-current .section-state { color: var(--primary); font-weight: 600; }
.section-meta { color: var(--muted); font-size: 12.5px; margin-top: 3px; }
.section-go {
  flex: none; display: inline-flex; align-items: center; gap: 4px; border: 1px solid var(--border-strong);
  background: transparent; color: var(--ink); border-radius: 999px; padding: 7px 12px; font-family: inherit;
  font-size: 13px; cursor: pointer; transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}
.section-go:hover:not(:disabled) { background: var(--ink); border-color: var(--ink); color: #fbf8f1; }
.section-go:disabled { cursor: default; color: var(--muted-2); border-color: var(--border); }
.practice-foot { margin-top: 16px; font-size: 12.5px; color: var(--muted-2); line-height: 1.75; }

.back-link {
  display: inline-flex; align-items: center; gap: 5px; border: none; background: none; padding: 0;
  font-family: inherit; font-size: 13px; color: var(--muted); cursor: pointer;
}
.back-link:hover { color: var(--primary); }
.section-head { margin: 18px 0 20px; }
.knowledge-card {
  background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--primary);
  border-radius: 6px 16px 16px 6px; padding: 20px 24px 18px;
}
.card-label { font-size: 12px; font-weight: 700; letter-spacing: 0.1em; color: var(--primary); }
.point-list { margin: 12px 0 0; padding-left: 22px; display: flex; flex-direction: column; gap: 8px; list-style: decimal; }
.point-list li { font-size: 16px; line-height: 1.8; color: var(--ink); padding-left: 3px; }
.point-list li::marker { color: var(--primary); font-family: var(--font-serif-num); font-size: 13px; }
.card-note { margin-top: 12px; font-size: 12px; color: var(--muted-2); }
.rule-line { margin: 16px 2px 0; font-size: 13px; color: var(--muted); line-height: 1.75; }
.practice-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-top: 20px; }

.quiz-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.quiz-progress { font-size: 12.5px; color: var(--muted); }
.quiz-head { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin: 18px 0 12px; }
.retry-flag { font-size: 12px; color: var(--primary); }
.question-card { background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: 26px 28px 24px; }
.q-kind {
  display: inline-flex; align-items: center; padding: 2px 9px; border-radius: 999px; font-size: 11.5px;
  color: var(--primary); background: var(--primary-soft); font-weight: 600;
}
.q-kind.is-ext { color: #4f5f8a; background: #eef1f8; }
.question-stem { font-family: var(--font-display); font-size: 23px; line-height: 1.55; margin: 12px 0 20px; color: var(--ink); }
.option-list { display: flex; flex-direction: column; gap: 9px; }
.option-list.is-judge { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.option {
  display: flex; align-items: flex-start; gap: 11px; width: 100%; text-align: left; cursor: pointer;
  border: 1px solid var(--border); background: var(--bg); border-radius: 12px; padding: 12px 14px;
  font-family: inherit; font-size: 15.5px; line-height: 1.7; color: var(--ink);
  transition: border-color 0.15s ease, background 0.15s ease;
}
.option:hover:not(:disabled) { border-color: var(--ink); background: var(--surface); }
.option:disabled { cursor: default; }
.option-key {
  flex: none; min-width: 24px; height: 24px; display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid var(--border-strong); border-radius: 50%; font-size: 11.5px; color: var(--muted);
}
.option-text { padding-top: 1px; }
.option.is-selected { border-color: var(--ink); background: var(--surface); }
.option.is-selected .option-key { border-color: var(--ink); color: var(--ink); }
.option.is-correct { border-color: #4f8a68; background: #f1f8f2; }
.option.is-correct .option-key { border-color: #4f8a68; background: #4f8a68; color: #fff; }
.option.is-wrong { border-color: var(--danger); background: #fbf1ef; }
.option.is-wrong .option-key { border-color: var(--danger); color: var(--danger); }
.option.is-dim { opacity: 0.6; }
.feedback { margin-top: 16px; padding: 14px 16px; border-radius: 10px; border-left: 3px solid var(--muted-2); background: var(--bg); }
.feedback.is-good { border-left-color: #4f8a68; background: #f1f8f2; }
.feedback.is-bad { border-left-color: #c58b34; background: #fbf6ec; }
.feedback-top { display: flex; align-items: center; gap: 7px; font-size: 14px; color: var(--ink); }
.feedback.is-good .feedback-top { color: #3d7355; }
.feedback.is-bad .feedback-top { color: #8f5d17; }
.feedback-copy { margin-top: 6px; font-size: 14px; line-height: 1.8; color: var(--ink-2); }
.evidence { margin-top: 11px; padding-top: 9px; border-top: 1px solid rgba(201, 191, 171, 0.45); }
.evidence-label { display: block; font-size: 11.5px; letter-spacing: 0.08em; color: var(--muted); margin-bottom: 3px; }
.evidence p { font-size: 13px; line-height: 1.75; color: var(--ink); }
.evidence-link { display: inline-block; margin-top: 4px; font-size: 12.5px; color: var(--primary); text-decoration: none; }
.evidence-link:hover { text-decoration: underline; }
.question-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-top: 18px; }

.retry-card, .done-card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: 32px 30px 28px;
}
.retry-card h2, .done-card h2 { font-family: var(--font-display); font-size: clamp(26px, 3.2vw, 34px); line-height: 1.35; margin: 7px 0 9px; }
.retry-sub, .done-sub { font-size: 14.5px; color: var(--ink-2); line-height: 1.85; max-width: 58ch; }
.done-mark {
  width: 50px; height: 50px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
  background: var(--ink); color: #fbf8f1; margin: 8px 0 2px;
}
.done-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-top: 20px; }
.extension-hint, .ext-note { margin-top: 14px; font-size: 12px; color: var(--muted-2); line-height: 1.7; }
.ext-head { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
.ext-model { font-size: 11.5px; color: var(--muted-2); }
.inline-error { margin-top: 12px; color: var(--danger); font-size: 13px; line-height: 1.7; }

@media (max-width: 720px) {
  .section-row { align-items: flex-start; padding: 14px 13px; gap: 10px; }
  .section-go { padding: 6px 10px; }
  .section-title-line h3 { font-size: 18px; }
  .question-card, .retry-card, .done-card { padding: 20px 16px 18px; border-radius: 15px; }
  .question-stem { font-size: 20px; }
  .option { font-size: 15px; padding: 11px 12px; }
  .knowledge-card { padding: 16px 16px 14px; }
  .point-list li { font-size: 15px; }
  .map-head { flex-direction: column; gap: 4px; }
}
</style>
