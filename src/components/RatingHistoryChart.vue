<script setup lang="ts">
/**
 * Rating 变化折线（cfviz 风格）。
 *
 * 数据由后端代理 Codeforces 的 user.rating 接口并缓存，前端不直接请求 CF——
 * CF 的 API 不允许浏览器跨域。
 */
import { computed } from 'vue'
import type { RatingHistoryEntry } from '../lib/api'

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
      class="h-24 w-full text-muted-foreground"
      preserveAspectRatio="none"
      role="img"
      aria-label="Rating 变化折线"
    >
      <path
        v-if="points.length >= 2"
        :d="linePath"
        fill="none"
        stroke="currentColor"
        stroke-width="1.5"
        stroke-linejoin="round"
      />
      <circle
        v-for="point in points"
        :key="`${point.entry.contest_id ?? point.entry.at}-${point.entry.rating}`"
        :cx="point.x"
        :cy="point.y"
        r="2"
        fill="currentColor"
      >
        <title>
          {{ point.entry.contest_name || '比赛' }} · {{ point.entry.rating }}（{{ point.entry.delta >= 0 ? '+' : '' }}{{ point.entry.delta }}）
        </title>
      </circle>
    </svg>

    <div v-if="stats" class="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
      <span>{{ stats.contests }} 场</span>
      <span>最高 <span class="font-mono text-foreground">{{ stats.maxRating }}</span></span>
      <span v-if="stats.bestRank != null">
        最佳排名 <span class="font-mono text-foreground">#{{ stats.bestRank }}</span>
      </span>
      <span>最大涨幅 <span class="font-mono text-foreground">+{{ stats.maxUp }}</span></span>
      <span v-if="stats.maxDown < 0">最大跌幅 <span class="font-mono text-foreground">{{ stats.maxDown }}</span></span>
    </div>
  </div>
</template>
