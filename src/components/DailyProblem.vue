<script setup lang="ts">
/**
 * 每日一题。
 *
 * 每天几道由后端的 BANDS 决定，按难度分档各一道。
 * 抽中的题当天固定，第二天凌晨 4 点（东八区）换——与练习数据的「一天」
 * 用同一个起点，免得出现「榜单算昨天、题目算今天」的错位。
 *
 * 题目全站统一：抽签只由日期决定，与「谁在看」无关。
 */
import CopyButton from './ui/CopyButton.vue'
import MemberName from './MemberName.vue'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import RefreshButton from './ui/RefreshButton.vue'
import Editorial from './Editorial.vue'
import {
  ApiError,
  dailyApi,
  type DailyProblemBoard,
  type DailyProblemEntry,
  type EditorialView,
} from '../lib/api'
import { useAuth } from '../lib/auth'
import ActionNotice from './ui/ActionNotice.vue'

const props = withDefaults(defineProps<{ compact?: boolean }>(), { compact: false })

const { isCampusMember, ensureLoaded } = useAuth()

const board = ref<DailyProblemBoard | null>(null)
const checkedInMembers = computed(() =>
  board.value?.checked_in_today_members ?? (board.value?.checked_in_today_names ?? [])
    .map((display_name, user_id) => ({ user_id, display_name, signature: '' })),
)
const loading = ref(true)
const error = ref('')

/** 题号 → 题解。和后端返回的题目按 key 对应。 */
const editorials = ref<Record<string, EditorialView>>({})
/** 展开着题解的题号。同时只开一道，避免页面太长。 */
const openEditorial = ref<string | null>(null)

function editorialFor(key: string): EditorialView | null {
  return editorials.value[key] ?? null
}

function hasEditorial(key: string): boolean {
  return editorialFor(key)?.available === true
}

function toggleEditorial(key: string) {
  openEditorial.value = openEditorial.value === key ? null : key
}

let serial = 0
onUnmounted(() => { serial++ })
async function load(): Promise<void> {
  const id = ++serial
  loading.value = true
  error.value = ''
  const [boardRes, editorialRes] = await Promise.allSettled([
    dailyApi.get(),
    dailyApi.editorials(),
  ])
  if (id !== serial) return
  if (boardRes.status === 'fulfilled') {
    board.value = boardRes.value
  } else {
    const exc = boardRes.reason
    error.value = exc instanceof ApiError ? exc.message : '加载失败'
  }
  if (editorialRes.status === 'fulfilled') {
    editorials.value = Object.fromEntries(
      editorialRes.value.problems.map((item) => [item.key, item]),
    )
  } else {
    editorials.value = {}
  }
  loading.value = false
}

onMounted(() => {
  void ensureLoaded()
  void load()
})

/** 档位的显示文字。接口给的是「800-1000」这种，直接显示就行。 */
function bandLabel(band: string): string {
  return band
}

/** 站内完成人数。这是本平台的数字，不是 CF 全站的。 */
function membersSolved(entry: DailyProblemEntry): string {
  if (entry.members_solved <= 0) return '无人通过'
  return `${entry.members_solved} 人通过`
}
</script>

<template>
  <div class="space-y-3">
    <!-- 头部：说明 + 签到状态 + 刷新 -->
    <div class="ui-chrome page-header">
      <div class="min-w-0">
        <h1 v-if="!props.compact" class="page-title">每日一题</h1>
        <h2 v-else class="text-base font-semibold tracking-tight">每日一题</h2>
        <p class="page-subtitle">每天 04:00 按难度更新</p>
        <p v-if="isCampusMember && board" class="mt-1 flex flex-wrap items-center gap-x-2 text-xs">
          <span v-if="board.checked_in_today" class="font-medium text-emerald-700 dark:text-emerald-400">今天已签到</span>
          <span v-else class="text-muted-foreground">今天还没签到</span>
          <span class="text-muted-foreground">
            累计 {{ board.checkin_days }} 天
            <template v-if="board.checkin_streak > 1"> · 连续 {{ board.checkin_streak }} 天</template>
          </span>
        </p>
      </div>

      <RefreshButton v-if="!props.compact || error" :busy="loading" @click="load" />
    </div>

    <ActionNotice :message="error" variant="error" />

    <p v-if="loading && !board" class="py-8 text-sm text-muted-foreground">正在抽题…</p>

    <p v-else-if="board && !board.problems.length" class="surface-card px-4 py-8 text-center text-sm text-muted-foreground">
      题库还没准备好。管理员同步一次 Codeforces 题库后就有题了。
    </p>

    <!-- 题目列表：一题一格，细线分隔 -->
    <div
      v-else-if="board"
      class="ui-chrome surface-card grid gap-px overflow-hidden bg-border/50"
      :class="props.compact ? 'sm:grid-cols-2' : board.problems.length >= 4 ? 'sm:grid-cols-2 lg:grid-cols-4' : 'sm:grid-cols-2 lg:grid-cols-3'"
    >
      <div v-for="problem in board.problems" :key="problem.key" class="flex min-w-0 flex-col gap-2 bg-card p-4">
        <div class="flex items-center justify-between gap-2">
          <span class="font-mono text-xs text-muted-foreground">{{ bandLabel(problem.band) }}</span>
          <span v-if="problem.solved" class="text-xs font-medium text-emerald-700 dark:text-emerald-400">已通过</span>
        </div>

        <div class="-my-2 flex items-center justify-between gap-1">
          <a
            :href="problem.url"
            target="_blank"
            rel="noopener noreferrer"
            class="min-w-0 break-words text-sm font-medium underline-offset-4 hover:underline"
          >
            <span class="mr-1.5 font-mono text-xs text-muted-foreground">{{ problem.key }}</span>
            {{ problem.name || '（题名待抓取）' }}
          </a>
          <CopyButton class="-mr-2" :text="problem.key" :label="`复制题号 ${problem.key}`" manual />
        </div>

        <div class="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1 pt-1 text-xs text-muted-foreground">
          <span v-if="problem.rating" class="font-mono">{{ problem.rating }} 分</span>
          <span v-if="isCampusMember">{{ membersSolved(problem) }}</span>
          <button
            v-if="hasEditorial(problem.key)"
            type="button"
            class="ml-auto font-medium transition-colors hover:text-foreground"
            :class="openEditorial === problem.key ? 'text-foreground' : ''"
            :aria-expanded="openEditorial === problem.key"
            @click="toggleEditorial(problem.key)"
          >
            {{ openEditorial === problem.key ? '收起题解' : '题解' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 题解展开区 -->
    <section v-if="board && openEditorial && hasEditorial(openEditorial)" class="select-text reveal-content surface-card p-4 sm:p-5">
      <div class="mb-3 flex flex-wrap items-baseline gap-x-2 gap-y-1">
        <h3 class="text-sm font-medium">
          <span class="mr-1.5 font-mono text-xs text-muted-foreground">{{ openEditorial }}</span>
          {{ editorialFor(openEditorial)?.name }}
        </h3>
        <button
          type="button"
          class="ml-auto text-xs text-muted-foreground hover:text-foreground"
          @click="openEditorial = null"
        >
          收起
        </button>
      </div>

      <!--
        :key 不能省。不加的话 Vue 会复用组件实例，展开的提示和「看完整题解」
        的状态会带到下一道题上。
      -->
      <Editorial :key="openEditorial" :editorial="editorialFor(openEditorial)!" />
    </section>

    <!-- 今日已签到成员（完整页且仅校内成员展示） -->
    <p v-if="!props.compact && isCampusMember && checkedInMembers.length" class="text-xs leading-6 text-muted-foreground">
      今日已签到（{{ checkedInMembers.length }}）：
      <template v-for="(member, index) in checkedInMembers" :key="member.user_id">
        <span v-if="index">、</span><MemberName :name="member.display_name" :signature="member.signature" />
      </template>
    </p>
  </div>
</template>
