<script setup lang="ts">
/**
 * Rating 变化折线（cfviz 风格）。
 *
 * 数据由后端代理 Codeforces 的 user.rating 接口并缓存，前端不直接请求 CF——
 * CF 的 API 不允许浏览器跨域。
 */
import { computed } from 'vue'
import type { RatingHistoryEntry } from '../lib/api'
import { getRatingHexColor } from '../lib/cfapi'

const props = defineProps<{ entries: RatingHistoryEntry[] }>()

const WIDTH = 600
const HEIGHT = 140
const PAD_X = 10
const PAD_Y = 12

const points = computed(() => {
  const entries = props.entries
  if (!entries.length) return []
  const ratings = entries.map((entry) => entry.rating)
  const min = Math.min(...ratings)
  const max = Math.max(...ratings)
  const span = max - min || 1
  const count = entries.length
  return entries.map((entry, index) => ({
    entry,
    x:
      count === 1
        ? WIDTH / 2
        : PAD_X + (index / (count - 1)) * (WIDTH - 2 * PAD_X),
    y: PAD_Y + (1 - (entry.rating - min) / span) * (HEIGHT - 2 * PAD_Y),
  }))
})

const linePath = computed(() =>
  points.value.map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x},${point.y}`).join(' '),
)

const areaPath = computed(() => {
  const list = points.value
  if (list.length < 2) return ''
  return `${linePath.value} L ${list[list.length - 1].x},${HEIGHT} L ${list[0].x},${HEIGHT} Z`
})

const lastRating = computed(() => props.entries.at(-1)?.rating ?? 0)
const strokeColor = computed(() => getRatingHexColor(lastRating.value))

const stats = computed(() => {
  const entries = props.entries
  if (!entries.length) return null
  const ratings = entries.map((entry) => entry.rating)
  const deltas = entries.map((entry) => entry.delta)
  const ranks = entries.map((entry) => entry.rank).filter((rank): rank is number => rank != null)
  return {
    contests: entries.length,
    maxRating: Math.max(...ratings),
    minRating: Math.min(...ratings),
    maxUp: Math.max(...deltas),
    maxDown: Math.min(...deltas),
    bestRank: ranks.length ? Math.min(...ranks) : null,
  }
})
</script>

<template>
  <div v-if="!entries.length" class="text-xs text-muted-foreground">还没有 Rating 记录</div>

  <div v-else class="space-y-2">
    <svg
      :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
      class="h-32 w-full"
      preserveAspectRatio="none"
      role="img"
      aria-label="Rating 变化折线"
    >
      <defs>
        <linearGradient id="ratingGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" :stop-color="strokeColor" stop-opacity="0.25" />
          <stop offset="100%" :stop-color="strokeColor" stop-opacity="0" />
        </linearGradient>
      </defs>
      <path v-if="areaPath" :d="areaPath" fill="url(#ratingGrad)" />
      <path
        v-if="points.length >= 2"
        :d="linePath"
        fill="none"
        :stroke="strokeColor"
        stroke-width="2"
        stroke-linejoin="round"
      />
      <circle
        v-for="point in points"
        :key="`${point.entry.contest_id ?? point.entry.at}-${point.entry.rating}`"
        :cx="point.x"
        :cy="point.y"
        r="2.5"
        :fill="strokeColor"
      >
        <title>
          {{ point.entry.contest_name || '比赛' }} · {{ point.entry.rating }}（{{
            point.entry.delta >= 0 ? '+' : ''
          }}{{ point.entry.delta }}）
        </title>
      </circle>
    </svg>

    <div v-if="stats" class="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-muted-foreground">
      <span>{{ stats.contests }} 场</span>
      <span>最高 <span class="font-mono text-foreground">{{ stats.maxRating }}</span></span>
      <span v-if="stats.bestRank != null">
        最佳排名 <span class="font-mono text-foreground">#{{ stats.bestRank }}</span>
      </span>
      <span>
        最大涨幅
        <span class="font-mono text-emerald-600 dark:text-emerald-500">+{{ stats.maxUp }}</span>
      </span>
      <span v-if="stats.maxDown < 0">
        最大跌幅
        <span class="font-mono text-red-600 dark:text-red-400">{{ stats.maxDown }}</span>
      </span>
    </div>
  </div>
</template>
