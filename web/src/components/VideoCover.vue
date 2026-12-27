<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { mediaUrl } from '../api'
import type { Video } from '../types'
import { firstChar } from '../utils/format'

/**
 * 视频封面：就绪视频用 <video preload="metadata"> 取首帧；
 * 未就绪 / 取帧失败 / 无媒体时退化为「首字母 + 时长」的渐变占位。
 * 不依赖后端不存在的 poster 字段。
 */
const props = defineProps<{ video: Video }>()

const ready = ref(false)
const failed = ref(false)
const videoEl = ref<HTMLVideoElement | null>(null)

const hasMedia = computed(
  () => props.video.latest_job?.state === 'ready' || Boolean(props.video.active_rev),
)

const src = computed(() => {
  if (!hasMedia.value) return ''
  // 用媒体片段定位到 0.1s，促使浏览器读取首帧而不是黑帧。
  return `${mediaUrl(props.video)}#t=0.1`
})

const initial = computed(() => firstChar(props.video.name))

const tone = computed(() => {
  const key = `${props.video.id}:${props.video.name}`
  let hash = 0
  for (let i = 0; i < key.length; i += 1) {
    hash = (hash * 31 + key.charCodeAt(i)) >>> 0
  }
  return hash % 6
})

// 只有“视频身份 / 索引版本”真的变化时才重置封面状态。
// 之前 watch 返回新数组，每次“刷新”列表都会误触发：ready 被清成 false，
// 但 <video> 并没有重新加载，于是 loadeddata 不再触发，封面永远退回首字占位。
watch(
  () => `${props.video.id}@${props.video.active_rev ?? ''}`,
  () => {
    ready.value = false
    failed.value = false
  },
)

function onLoadedData(): void {
  ready.value = true
  failed.value = false
}

function onError(): void {
  failed.value = true
  ready.value = false
}

function nudgeFirstFrame(): void {
  const el = videoEl.value
  if (!el || ready.value) return
  try {
    if (el.readyState < 2 && Number.isFinite(el.duration) && el.duration > 0.2) {
      el.currentTime = 0.1
    }
  } catch {
    /* 首帧定位失败时保留渐变占位 */
  }
}
</script>

<template>
  <div
    class="cover"
    :class="[`tone-${tone}`, { 'is-video-ready': ready }]"
    aria-hidden="true"
  >
    <div v-if="!ready" class="cover-fallback">
      <span class="cover-ring cover-ring--a"></span>
      <span class="cover-ring cover-ring--b"></span>
      <span class="cover-glyph">{{ initial }}</span>
    </div>
    <video
      v-if="hasMedia && !failed"
      ref="videoEl"
      class="cover-video"
      :class="{ 'is-visible': ready }"
      :src="src"
      preload="metadata"
      muted
      playsinline
      tabindex="-1"
      @loadeddata="onLoadedData"
      @loadedmetadata="nudgeFirstFrame"
      @error="onError"
    ></video>
    <div class="cover-shade"></div>
  </div>
</template>

<style scoped>
.cover {
  position: relative;
  aspect-ratio: 16 / 9;
  width: 100%;
  overflow: hidden;
  isolation: isolate;
  background: #231f19;
  color: var(--c-ink, #f1e7d2);
}

.tone-0 {
  --c1: #2e423b;
  --c2: #101b18;
  --c-ink: #f1e7d2;
  --c-accent: #d9a25a;
}
.tone-1 {
  --c1: #74301f;
  --c2: #35140c;
  --c-ink: #f7ead6;
  --c-accent: #efb66c;
}
.tone-2 {
  --c1: #6b4a1d;
  --c2: #30210b;
  --c-ink: #f7ead4;
  --c-accent: #f0c37c;
}
.tone-3 {
  --c1: #2b3a50;
  --c2: #101925;
  --c-ink: #f2e9d8;
  --c-accent: #e0a45b;
}
.tone-4 {
  --c1: #414c2b;
  --c2: #1a2110;
  --c-ink: #f1ebd8;
  --c-accent: #d8b26a;
}
.tone-5 {
  --c1: #4d2c41;
  --c2: #21111b;
  --c-ink: #f7e9dd;
  --c-accent: #e4b074;
}

.cover-fallback {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(120% 140% at 100% 0%, var(--c1) 0%, var(--c2) 78%);
  color: var(--c-ink);
}

.cover-fallback::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image: repeating-linear-gradient(
    90deg,
    rgba(255, 250, 240, 0.055) 0 1px,
    transparent 1px 48px
  );
  opacity: 0.9;
}

.cover-fallback::after {
  content: "";
  position: absolute;
  left: 30px;
  right: 30px;
  bottom: 48px;
  height: 1px;
  background: currentColor;
  opacity: 0.18;
}

.cover-ring {
  position: absolute;
  border-radius: 50%;
  border: 1px solid currentColor;
  opacity: 0.16;
  pointer-events: none;
}

.cover-ring--a {
  width: 58%;
  aspect-ratio: 1;
  right: -16%;
  top: -30%;
}

.cover-ring--b {
  width: 40%;
  aspect-ratio: 1;
  left: -13%;
  bottom: -30%;
  border-width: 1px;
  opacity: 0.1;
}

.cover-glyph {
  position: relative;
  z-index: 1;
  font-family: var(--font-display);
  font-size: clamp(62px, 7.4vw, 100px);
  font-weight: 900;
  line-height: 1;
  letter-spacing: -0.03em;
  opacity: 0.93;
  text-shadow: 0 10px 30px rgba(0, 0, 0, 0.28);
  transform: translateY(-4px);
  user-select: none;
  color: var(--c-ink);
}

.cover-video {
  position: absolute;
  inset: 0;
  z-index: 2;
  width: 100%;
  height: 100%;
  object-fit: cover;
  opacity: 0;
  background: #14110d;
  transition: opacity 0.3s ease;
}

.cover-video.is-visible {
  opacity: 1;
}

.cover-shade {
  position: absolute;
  inset: 0;
  z-index: 3;
  pointer-events: none;
  background: linear-gradient(
    to bottom,
    rgba(20, 17, 13, 0.26) 0%,
    rgba(20, 17, 13, 0) 32%,
    rgba(20, 17, 13, 0) 58%,
    rgba(20, 17, 13, 0.46) 100%
  );
}
</style>
