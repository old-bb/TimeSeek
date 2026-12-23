<script setup lang="ts">
import { computed } from 'vue'

/**
 * 内联 SVG 图标（手写路径，不引外部图标库 / 字体，离线可用）。
 */
const props = withDefaults(
  defineProps<{
    name: string
    size?: number | string
    strokeWidth?: number
  }>(),
  { size: 18, strokeWidth: 1.8 },
)

const ICONS: Record<string, string> = {
  play: '<path d="M8 5.3v13.4L19.2 12z" fill="currentColor" stroke="none"/>',
  upload:
    '<path d="M12 16V4"/><path d="m7 9 5-5 5 5"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>',
  film:
    '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M7.5 4v16M16.5 4v16M3 9h4.5M3 15h4.5M16.5 9H21M16.5 15H21"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/>',
  clock: '<circle cx="12" cy="12" r="8.6"/><path d="M12 7.2v5l3.3 2"/>',
  'arrow-left': '<path d="M19 12H5"/><path d="m11 6-6 6 6 6"/>',
  'arrow-right': '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
  'chevron-down': '<path d="m6 9 6 6 6-6"/>',
  'chevron-right': '<path d="m9 6 6 6-6 6"/>',
  refresh:
    '<path d="M20 11a8 8 0 0 0-14.8-4"/><path d="M4 4v4h4"/><path d="M4 13a8 8 0 0 0 14.8 4"/><path d="M20 20v-4h-4"/>',
  x: '<path d="m6 6 12 12M18 6 6 18"/>',
  check: '<path d="m5 12.5 4.6 4.5L19 6.8"/>',
  'check-circle':
    '<circle cx="12" cy="12" r="8.8"/><path d="m8.3 12.3 2.5 2.5 4.9-5.2"/>',
  'alert-triangle':
    '<path d="M10.3 4.4 2.6 17.6a2 2 0 0 0 1.7 3h15.4a2 2 0 0 0 1.7-3L13.7 4.4a2 2 0 0 0-3.4 0Z"/><path d="M12 9.5v4.2"/><path d="M12 17h.01"/>',
  'alert-circle':
    '<circle cx="12" cy="12" r="8.8"/><path d="M12 7.8v4.9"/><path d="M12 16.2h.01"/>',
  info: '<circle cx="12" cy="12" r="8.8"/><path d="M12 11v5.4"/><path d="M12 7.7h.01"/>',
  'shield-check':
    '<path d="M12 3.2 4.5 6v5.7c0 4.5 3.2 7.3 7.5 8.9 4.3-1.6 7.5-4.4 7.5-8.9V6z"/><path d="m8.6 11.8 2.4 2.4 4.4-4.8"/>',
  'search-x':
    '<circle cx="10.8" cy="10.8" r="6.8"/><path d="m20 20-3.5-3.5"/><path d="m8.3 8.3 5 5M13.3 8.3l-5 5"/>',
  volume:
    '<path d="M4 9.8v4.4h3.7l4.8 3.9V5.9L7.7 9.8z"/><path d="M16.2 9.2a4 4 0 0 1 0 5.6"/><path d="M18.8 6.7a7.6 7.6 0 0 1 0 10.6"/>',
  screen:
    '<rect x="3" y="4.5" width="18" height="12.5" rx="2.2"/><path d="M8.5 20.5h7M12 17v3.5"/><path d="M7 13.5 10 10l2.4 2.1L16.5 8"/>',
  sparkles:
    '<path d="m11 3.6 1.7 4.8 4.8 1.7-4.8 1.7L11 16.6l-1.7-4.8-4.8-1.7 4.8-1.7z"/><path d="M18.5 15.4v4.2M16.4 17.5h4.2"/>',
  'external-link':
    '<path d="M14 4h6v6"/><path d="M20 4 10.5 13.5"/><path d="M18.5 14.5V18a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7.5a2 2 0 0 1 2-2h3.5"/>',
  copy: '<rect x="9" y="9" width="11" height="11" rx="2.2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/>',
  chart: '<path d="M4 20V4"/><path d="M4 20h16"/><path d="M8 16v-5M12.5 16V7M17 16v-7.5"/>',
  flask:
    '<path d="M9.2 3.5h5.6"/><path d="M10 3.5v5.6L4.7 18a2 2 0 0 0 1.8 3h11a2 2 0 0 0 1.8-3L14 9.1V3.5"/><path d="M7.6 15.2h8.8"/>',
  list: '<path d="M9 6h12M9 12h12M9 18h12"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
  target:
    '<circle cx="12" cy="12" r="8.6"/><circle cx="12" cy="12" r="4.2"/><circle cx="12" cy="12" r=".6" fill="currentColor"/>',
  captions:
    '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M7 11.3h3.2M12.5 11.3H17M7 14.7h5.2M15.4 14.7H17"/>',
  terminal: '<path d="m4.5 7 5 5-5 5"/><path d="M12 17h7.5"/>',
  'arrow-up-right': '<path d="M7 17 17 7"/><path d="M8.5 7H17v8.5"/>',
  'refresh-ccw':
    '<path d="M4 11a8 8 0 0 1 14.8-4"/><path d="M20 4v4h-4"/><path d="M20 13a8 8 0 0 1-14.8 4"/><path d="M4 20v-4h4"/>',
  image:
    '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><circle cx="8.5" cy="10" r="1.6"/><path d="m4 17 5-4.5 4 3.5 2.5-2.2L20 17.5"/>',
  'corner-down-right': '<path d="M5 5v6a3 3 0 0 0 3 3h11"/><path d="m15 10 5 4-5 4"/>',
}

const markup = computed(() => ICONS[props.name] ?? ICONS.info)
</script>

<template>
  <svg
    class="app-icon"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    :stroke-width="strokeWidth"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
    v-html="markup"
  />
</template>

<style scoped>
.app-icon {
  display: inline-block;
  flex: none;
  vertical-align: -0.18em;
  overflow: visible;
}
</style>
