<script setup lang="ts">
import type { AgentOpinion } from '../types'

defineProps<{
  agents: AgentOpinion[]
  consensus?: string
  dissent?: string[]
}>()
</script>

<template>
  <section class="crew" aria-label="助教团评议">
    <div class="crew-row">
      <span class="crew-label">助教团核对过</span>
      <ul class="crew-people">
        <li v-for="a in agents" :key="a.id" class="person" :title="`${a.name}：${a.verdict_label}`">
          <span class="dot" :class="`tone-${a.tone}`" aria-hidden="true"></span>{{ a.name }}
        </li>
      </ul>
    </div>
    <details class="crew-more">
      <summary>他们各自怎么说</summary>
      <div class="crew-grid">
        <article v-for="a in agents" :key="a.id" class="crew-card">
          <div class="crew-head">
            <span class="dot" :class="`tone-${a.tone}`" aria-hidden="true"></span>
            <h4>{{ a.name }}</h4>
            <span class="crew-role">{{ a.role }}</span>
            <span class="crew-verdict">{{ a.verdict_label }}</span>
          </div>
          <p class="crew-summary">{{ a.summary }}</p>
          <ul v-if="a.findings.length" class="crew-findings">
            <li v-for="(f, j) in a.findings" :key="j">{{ f }}</li>
          </ul>
        </article>
      </div>
      <div v-if="consensus" class="crew-consensus">
        <p>{{ consensus }}</p>
        <p v-if="dissent?.length" class="crew-dissent">保留意见：{{ dissent.join('；') }}</p>
      </div>
    </details>
  </section>
</template>

<style scoped>
.crew { margin-top: 18px; padding-top: 14px; border-top: 1px solid var(--border); }
.crew-row { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 16px; }
.crew-label { font-size: 12.5px; color: var(--muted); }
.crew-people { display: flex; flex-wrap: wrap; gap: 6px 18px; }
.person { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; color: var(--ink-2); }
.dot { width: 7px; height: 7px; border-radius: 50%; background: var(--muted-2); flex: none; }
.dot.tone-good { background: var(--ok); }
.dot.tone-warn { background: #c58b34; }
.dot.tone-bad { background: var(--danger); }
.dot.tone-info { background: var(--muted-2); }
.crew-more { margin-top: 8px; }
.crew-more summary { width: fit-content; cursor: pointer; font-size: 12.5px; color: var(--muted); list-style: none; display: inline-flex; align-items: center; gap: 4px; }
.crew-more summary::-webkit-details-marker { display: none; }
.crew-more summary::before { content: '＋'; font-size: 12px; color: var(--primary); }
.crew-more[open] summary::before { content: '－'; }
.crew-more summary:hover { color: var(--primary); }
.crew-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-top: 12px; }
.crew-card { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 13px 15px; }
.crew-head { display: flex; align-items: baseline; flex-wrap: wrap; gap: 5px 8px; }
.crew-head h4 { font-size: 14px; color: var(--ink); }
.crew-role { font-size: 12px; color: var(--muted); }
.crew-verdict { margin-left: auto; font-size: 12px; color: var(--ink-2); }
.crew-summary { margin-top: 7px; font-size: 13px; line-height: 1.75; color: var(--ink-2); }
.crew-findings { margin-top: 7px; display: flex; flex-direction: column; gap: 3px; }
.crew-findings li { position: relative; padding-left: 10px; font-size: 12px; line-height: 1.7; color: var(--muted); }
.crew-findings li::before { content: '·'; position: absolute; left: 0; color: var(--primary); }
.crew-consensus { margin-top: 12px; font-size: 12.5px; line-height: 1.75; color: var(--muted); }
.crew-dissent { color: var(--muted-2); font-size: 12px; margin-top: 2px; }
@media (max-width: 720px) { .crew-grid { grid-template-columns: minmax(0, 1fr); } }
@media print { .crew-more { display: none; } }
</style>
