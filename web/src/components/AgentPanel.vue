<script setup lang="ts">
import type { AgentOpinion } from '../types'

defineProps<{
  agents: AgentOpinion[]
  consensus?: string
  dissent?: string[]
}>()
</script>

<template>
  <section class="agent-panel" aria-label="多智能体评议记录">
    <div class="agent-head">
      <div>
        <p class="agent-kicker">MULTI-AGENT REVIEW</p>
        <h3>五角色评议记录</h3>
      </div>
      <p class="agent-head-note">本地规则智能体 · 每条意见可追溯到证据</p>
    </div>
    <div class="agent-grid">
      <article v-for="(a, i) in agents" :key="a.id" class="agent-card" :class="`tone-${a.tone}`">
        <div class="agent-top">
          <span class="agent-no">{{ String(i + 1).padStart(2, '0') }}</span>
          <div class="agent-name">
            <h4>{{ a.name }}</h4>
            <p>{{ a.role }}</p>
          </div>
          <span class="agent-verdict">{{ a.verdict_label }}</span>
        </div>
        <p class="agent-summary">{{ a.summary }}</p>
        <ul v-if="a.findings.length" class="agent-findings">
          <li v-for="(f, j) in a.findings" :key="j">{{ f }}</li>
        </ul>
      </article>
    </div>
    <div v-if="consensus" class="agent-consensus">
      <span class="consensus-label">评议主席汇总</span>
      <p>{{ consensus }}</p>
      <p v-if="dissent?.length" class="agent-dissent">
        <b>保留意见：</b>{{ dissent.join('；') }}
      </p>
    </div>
  </section>
</template>

<style scoped>
.agent-panel { margin-top: 22px; }
.agent-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 10px; }
.agent-kicker { font-size: 9.5px; letter-spacing: 0.16em; color: var(--primary); font-weight: 700; }
.agent-head h3 { font-family: var(--font-display); font-size: 22px; margin-top: 2px; }
.agent-head-note { color: var(--muted); font-size: 11.5px; }
.agent-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }
.agent-card {
  background: var(--surface); border: 1px solid var(--border); border-top: 3px solid var(--border-strong);
  padding: 12px 12px 11px; border-radius: 3px; display: flex; flex-direction: column; min-width: 0;
}
.agent-card.tone-good { border-top-color: var(--ok); }
.agent-card.tone-warn { border-top-color: var(--warn); }
.agent-card.tone-bad { border-top-color: var(--danger); }
.agent-card.tone-info { border-top-color: var(--muted-2); }
.agent-top { display: flex; align-items: flex-start; gap: 6px; flex-wrap: wrap; }
.agent-no { font-family: var(--font-serif-num); color: var(--primary); font-size: 12px; line-height: 1.5; }
.agent-name { flex: 1; min-width: 70px; }
.agent-name h4 { font-size: 12.5px; color: var(--ink); line-height: 1.3; }
.agent-name p { font-size: 10px; color: var(--muted); line-height: 1.35; margin-top: 1px; }
.agent-verdict {
  font-size: 10px; font-weight: 700; padding: 2px 6px; border-radius: 999px; line-height: 1.5;
  background: var(--surface-2); color: var(--ink-2); border: 1px solid var(--border);
  align-self: flex-start; margin-left: auto;
}
.tone-good .agent-verdict { background: var(--ok-soft); border-color: var(--ok-border); color: var(--ok); }
.tone-warn .agent-verdict { background: var(--warn-soft); border-color: var(--warn-border); color: var(--warn); }
.tone-bad .agent-verdict { background: var(--danger-soft); border-color: var(--danger-border); color: var(--danger); }
.agent-summary { font-size: 11.2px; line-height: 1.6; color: var(--ink-2); margin-top: 8px; }
.agent-findings { margin-top: 8px; padding-top: 6px; border-top: 1px dashed var(--border); display: flex; flex-direction: column; gap: 4px; }
.agent-findings li { font-size: 10.2px; line-height: 1.55; color: var(--muted); padding-left: 9px; position: relative; word-break: break-word; }
.agent-findings li::before { content: '·'; position: absolute; left: 0; color: var(--primary); }
.agent-consensus { margin-top: 10px; padding: 10px 14px; background: var(--surface-2); border-left: 3px solid var(--primary); font-size: 12px; color: var(--ink-2); line-height: 1.65; }
.consensus-label { font-weight: 700; color: var(--primary); margin-right: 8px; font-size: 11px; }
.agent-consensus p { display: inline; }
.agent-dissent { display: block !important; margin-top: 3px; color: var(--muted); font-size: 11px; }
@media (max-width: 1100px) { .agent-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 700px) { .agent-grid { grid-template-columns: minmax(0, 1fr); } }
@media print { .agent-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
