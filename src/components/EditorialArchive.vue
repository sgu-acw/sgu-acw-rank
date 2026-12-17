<script setup lang="ts">
/**
 * 往日的每日一题。
 *
 * 列出有题目的日期，点开看那天的三道题和题解。过去的日子已经结束，
 * 不该还能签到，所以这里只读。
 *
 * 题解按公布状态分三种显示：已公布（可展开）、生成失败、还没生成。
 * 服务端只返回已公布的内容，所以这里不用做权限判断。
 */
import { ChevronDown } from 'lucide-vue-next'
import { Button } from './ui/button'
import { onMounted, onUnmounted, ref } from 'vue'
import Editorial from './Editorial.vue'
import {
  ApiError,
  dailyApi,
  type DayEditorials,
  type EditorialView,
  type RecentDay,
} from '../lib/api'
import { useAuth } from '../lib/auth'
import ActionNotice from './ui/ActionNotice.vue'

const { user, ensureLoaded } = useAuth()

const days = ref<RecentDay[]>([])
const loading = ref(true)
const error = ref('')

/** 当前展开的日期。同时只开一天。 */
const openDay = ref<string | null>(null)
const dayEditorials = ref<DayEditorials | null>(null)
const dayLoading = ref(false)
/** 展开着题解的题号。 */
const openEditorial = ref<string | null>(null)

function formatDay(day: string): string {
  const [, month, date] = day.split('-')
  return `${Number(month)} 月 ${Number(date)} 日`
}

function weekday(day: string): string {
  const names = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  return names[new Date(`${day}T00:00:00`).getDay()] ?? ''
}

function editorialFor(key: string): EditorialView | null {
  return dayEditorials.value?.problems.find((p) => p.key === key) ?? null
}

/**
 * 题解入口要不要显示。
 *
 * 只有已公布的才显示。往日里未公布的多半是生成失败或还在跑，对查阅的人
 * 来说等于「没有这道题的题解」——给个点进去写「正在生成」的入口没有意义。
 */
function hasEditorial(key: string): boolean {
  return editorialFor(key)?.available === true
}

let dayRequest = 0
let listRequest = 0
onUnmounted(() => { dayRequest++; listRequest++ })

async function load() {
  const id = ++listRequest
  loading.value = true
  error.value = ''
  try {
    const result = await dailyApi.recentDays(60)
    if (id === listRequest) days.value = result
  } catch (exc) {
    if (id !== listRequest) return
    error.value = exc instanceof ApiError ? exc.message : '加载失败'
  } finally {
    if (id === listRequest) loading.value = false
  }
}

onMounted(() => {
  void ensureLoaded()
  void load()
})

async function toggleDay(day: string) {
  const id = ++dayRequest
  error.value = ''
  if (openDay.value === day) {
    openDay.value = null
    dayEditorials.value = null
    openEditorial.value = null
    return
  }

  openDay.value = day
  openEditorial.value = null
  dayEditorials.value = null
  dayLoading.value = true
  try {
    const result = await dailyApi.editorials(day)
    if (id === dayRequest) dayEditorials.value = result
  } catch (exc) {
    if (id !== dayRequest) return
    error.value = exc instanceof ApiError ? exc.message : '加载失败'
    openDay.value = null
  } finally {
    if (id === dayRequest) dayLoading.value = false
  }
}
</script>

<template>
  <div class="space-y-3">
    <h2 class="section-title">往日题目与题解</h2>

    <ActionNotice :message="error" variant="error" />

    <p v-if="loading" class="py-6 text-sm text-muted-foreground">正在读取…</p>

    <Button v-else-if="error && !days.length" variant="outline" @click="load">重试</Button>
    <p v-else-if="!days.length" class="py-6 text-sm text-muted-foreground">还没有往日的记录</p>

    <div v-else class="surface-card overflow-hidden">
      <div v-for="item in days" :key="item.day" class="border-b border-border/50 last:border-b-0">
        <!-- 日期行 -->
        <button
          type="button"
          class="row-action flex w-full items-center gap-3 px-4 py-3 text-left"
          :aria-expanded="openDay === item.day"
          @click="toggleDay(item.day)"
        >
          <span class="shrink-0 sm:w-24 text-sm font-medium">{{ formatDay(item.day) }}</span>
          <span class="hidden w-10 shrink-0 text-xs sm:inline text-muted-foreground">{{ weekday(item.day) }}</span>
          <span class="min-w-0 flex-1 text-xs text-muted-foreground">
            {{ item.problem_count }} 道题
            <template v-if="item.editorial_count > 0"> · {{ item.editorial_count }} 篇题解</template>
          </span>
          <span
            v-if="user && item.problem_count > 0"
            class="shrink-0 text-xs"
            :class="item.solved_count > 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-muted-foreground'"
          >
            {{ item.solved_count > 0 ? `已写 ${item.solved_count}/${item.problem_count}` : '未写' }}
          </span>
          <ChevronDown class="size-4 shrink-0 text-muted-foreground transition-transform" :class="{ 'rotate-180': openDay === item.day }" aria-hidden="true" />
        </button>

        <!-- 展开的那天 -->
        <div v-if="openDay === item.day" class="reveal-content border-t border-border/50 bg-muted/20">
          <p v-if="dayLoading" class="px-4 py-3 text-xs text-muted-foreground">正在读取…</p>

          <template v-else-if="dayEditorials">
            <div v-for="problem in dayEditorials.problems" :key="problem.key" class="border-b border-border/50 last:border-b-0">
              <div class="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5">
                <span class="font-mono text-xs text-muted-foreground">{{ problem.key }}</span>
                <a
                  :href="problem.url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="text-sm font-medium underline-offset-4 hover:underline"
                >
                  {{ problem.name || '（题名待抓取）' }}
                </a>
                <span v-if="problem.rating" class="font-mono text-xs text-muted-foreground">{{ problem.rating }} 分</span>
                <span v-if="user && problem.solved" class="text-xs font-medium text-emerald-700 dark:text-emerald-400">写过了</span>
                <button
                  v-if="hasEditorial(problem.key)"
                  type="button"
                  class="ml-auto text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
                  :aria-expanded="openEditorial === problem.key"
                  @click="openEditorial = openEditorial === problem.key ? null : problem.key"
                >
                  {{ openEditorial === problem.key ? '收起题解' : '题解' }}
                </button>
              </div>

              <div v-if="openEditorial === problem.key && hasEditorial(problem.key)" class="border-t border-border/50 px-4 py-3">
                <!-- :key 见 DailyProblem.vue 的说明：不加会带着上一道题的展开状态。 -->
                <Editorial :key="problem.key" :editorial="editorialFor(problem.key)!" />
              </div>
            </div>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>
