<script setup lang="ts">
/**
 * 练习砖墙：一天一块砖，颜色深浅代表当天过了几题。
 *
 * 和原来那根「最近 14 天」柱状图比，砖墙能一眼看出长期节奏：哪几天断了、
 * 哪段时间密集、最近是不是在坚持。色阶是固定的（1 / 2-3 / 4-6 / 7+），
 * 不随某个人当周最大值缩放，这样不同人、不同时间看到的颜色含义一致。
 *
 * 砖块边长随容器宽度自适应：桌面能铺满一整年，窄屏保底 8px 横向滚动。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { PracticeDay } from '../lib/api'

const props = defineProps<{
  days: PracticeDay[]
}>()

const GAP = 2
const ROWS = 7
/** 砖块边长范围：再小就点不中了，宁可横向滚动。 */
const MIN_CELL = 8
const MAX_CELL = 14

interface Brick {
  date: string
  count: number
  level: number
}

interface WeekColumn {
  bricks: (Brick | null)[]
  monthLabel: string
}

const scrollRef = ref<HTMLElement | null>(null)
const selected = ref<Brick | null>(null)
const cellSize = ref(11)

function levelOf(count: number): number {
  if (count <= 0) return 0
  if (count === 1) return 1
  if (count <= 3) return 2
  if (count <= 6) return 3
  return 4
}

function levelClass(level: number): string {
  switch (level) {
    case 1:
      return 'bg-primary/25'
    case 2:
      return 'bg-primary/45'
    case 3:
      return 'bg-primary/70'
    case 4:
      return 'bg-primary'
    default:
      return 'bg-muted'
  }
}

function parseIso(iso: string): Date {
  return new Date(`${iso}T00:00:00`)
}

function formatIso(date: Date): string {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

function addDays(date: Date, days: number): Date {
  const next = new Date(date)
  next.setDate(next.getDate() + days)
  return next
}

/** 把每日数据排成「周一在顶、每周一列」的砖墙。 */
const columns = computed<WeekColumn[]>(() => {
  if (!props.days.length) return []
  const counts = new Map(props.days.map((day) => [day.date, day.count]))
  const start = parseIso(props.days[0].date)
  const end = parseIso(props.days[props.days.length - 1].date)
  // 周一为一周的第一天（getDay: 周日 0，周一 1）。
  const firstWeekday = (start.getDay() + 6) % 7

  const out: WeekColumn[] = []
  let cursor = addDays(start, -firstWeekday)
  let lastMonth = -1
  while (cursor <= end) {
    const bricks: (Brick | null)[] = []
    let firstMonth = -1
    for (let row = 0; row < ROWS; row++) {
      const day = addDays(cursor, row)
      const iso = formatIso(day)
      const count = counts.get(iso)
      if (count === undefined) {
        bricks.push(null)
        continue
      }
      if (firstMonth === -1) firstMonth = day.getMonth()
      bricks.push({ date: iso, count, level: levelOf(count) })
    }
    let monthLabel = ''
    if (firstMonth !== -1 && firstMonth !== lastMonth) {
      monthLabel = `${firstMonth + 1} 月`
      lastMonth = firstMonth
    }
    out.push({ bricks, monthLabel })
    cursor = addDays(cursor, ROWS)
  }
  return out
})

const wall = ref<HTMLElement | null>(null)
const tip = ref<{ x: number; y: number; below: boolean } | null>(null)

function showTip(brick: Brick, event: Event) {
  if (!wall.value) return
  const cell = (event.currentTarget as HTMLElement).getBoundingClientRect()
  const bounds = wall.value.getBoundingClientRect()
  const below = cell.top < 100
  tip.value = {
    x: cell.left - bounds.left + cell.width / 2,
    y: (below ? cell.bottom + 6 : cell.top - 6) - bounds.top,
    below,
  }
  selected.value = brick
}

/** 根据容器宽度选砖块边长：能铺满一整年就铺满，铺不下就保底 8px 横向滚动。 */
function fitCell() {
  const el = scrollRef.value
  if (!el) return
  tip.value = null
  const width = el.clientWidth
  const weeks = columns.value.length
  if (!weeks || width <= 0) return
  const fitted = Math.floor((width - (weeks - 1) * GAP) / weeks)
  cellSize.value = Math.max(MIN_CELL, Math.min(MAX_CELL, fitted))
}

let resizeObserver: ResizeObserver | null = null

/** 窄屏只露出最近几周没有意义——直接滚到最右边（最新的一天）。 */
function scrollToLatest() {
  const el = scrollRef.value
  if (el) el.scrollLeft = el.scrollWidth
}

onMounted(() => {
  // 默认显示最近一天的数字，不用先悬停才知道今天做了多少。
  const last = props.days[props.days.length - 1]
  if (last) selected.value = { date: last.date, count: last.count, level: levelOf(last.count) }
  void nextTick(() => {
    fitCell()
    scrollToLatest()
  })
  if (typeof ResizeObserver !== 'undefined' && scrollRef.value) {
    resizeObserver = new ResizeObserver(() => {
      fitCell()
    })
    resizeObserver.observe(scrollRef.value)
  }
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  resizeObserver = null
})

watch(
  () => props.days,
  (days) => {
    const last = days[days.length - 1]
    selected.value = last
      ? { date: last.date, count: last.count, level: levelOf(last.count) }
      : null
    void nextTick(() => {
      fitCell()
      scrollToLatest()
    })
  },
)
</script>

<template>
  <div ref="wall" class="ui-chrome relative space-y-2" @keydown.esc="tip = null">
    <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
      <span v-if="selected" class="font-mono">{{ selected.date.slice(5) }} · {{ selected.count }} 题</span>
      <span v-else>还没有练习记录</span>
      <span class="flex items-center gap-1">
        少
        <span
          v-for="level in [0, 1, 2, 3, 4]"
          :key="level"
          class="h-2 w-2 rounded-[2px]"
          :class="levelClass(level)"
        />
        多
      </span>
    </div>

    <div v-if="columns.length" ref="scrollRef" class="overflow-x-auto pb-1" @scroll="tip = null">
      <div class="inline-flex flex-col gap-1">
        <!-- 月份标签：某列出现新月份时写在列顶 -->
        <div class="flex" :style="{ gap: `${GAP}px` }">
          <div
            v-for="(column, idx) in columns"
            :key="idx"
            class="relative"
            :style="{ width: `${cellSize}px`, height: '12px' }"
          >
            <span
              v-if="column.monthLabel"
              class="absolute left-0 top-0 whitespace-nowrap text-[10px] leading-none text-muted-foreground"
            >
              {{ column.monthLabel }}
            </span>
          </div>
        </div>

        <div
          class="grid"
          :style="{
            gridTemplateRows: `repeat(${ROWS}, ${cellSize}px)`,
            gridAutoFlow: 'column',
            gap: `${GAP}px`,
          }"
        >
          <template v-for="(column, colIdx) in columns" :key="colIdx">
            <template v-for="(brick, rowIdx) in column.bricks" :key="`${colIdx}-${rowIdx}`">
              <button
                v-if="brick"
                type="button"
                :aria-label="`${brick.date} 完成 ${brick.count} 题`"
                class="rounded-[2px] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                :class="[
                  levelClass(brick.level),
                  selected?.date === brick.date ? 'ring-1 ring-foreground/40' : '',
                ]"
                :style="{ width: `${cellSize}px`, height: `${cellSize}px` }"
                @mouseenter="showTip(brick, $event)"
                @mouseleave="tip = null"
                @focus="showTip(brick, $event)"
                @blur="tip = null"
                @click="showTip(brick, $event)"
              />
              <span
                v-else
                aria-hidden="true"
                :style="{ width: `${cellSize}px`, height: `${cellSize}px` }"
              />
            </template>
          </template>
        </div>
      </div>
    </div>
    <div
      v-if="tip && selected"
      role="tooltip"
      class="pointer-events-none absolute z-20 !mt-0 w-40 max-w-full -translate-x-1/2 rounded-md bg-foreground px-2 py-1.5 text-center text-xs tabular-nums text-background shadow-sm"
      :class="{ '-translate-y-full': !tip.below }"
      :style="{ left: `clamp(min(5rem, 50%), ${tip.x}px, max(50%, 100% - 5rem))`, top: `${tip.y}px` }"
    >
      {{ selected.date }} · 完成 {{ selected.count }} 题
    </div>
  </div>
</template>
