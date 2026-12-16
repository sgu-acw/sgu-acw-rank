<script setup lang="ts">
/**
 * 榜单。三个维度：
 *
 * * **练习量**：按天统计的过题数，同平台的主号小号按人合并。
 * * **Rating**：平台上的等级分，以账号为单位。
 * * **签到**：做对当天每日一题任意一道的连续天数。
 *
 * 数据由后端定时同步平台得来，页面只读。
 */
import MemberName from './MemberName.vue'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import AccessGate from './AccessGate.vue'
import MemberDialog from './MemberDialog.vue'
import { Button } from './ui/button'
import { Input } from './ui/input'
import RefreshButton from './ui/RefreshButton.vue'
import {
  ApiError,
  PLATFORM_META,
  dailyApi,
  practiceApi,
  type CheckinBoard,
  type DailySolversBoard,
  type Platform,
  type PracticeEntry,
  type PracticeRank,
  type RatingBoard,
  type SyncStatus,
} from '../lib/api'
import { useAuth } from '../lib/auth'
import { formatEnrollYear } from '../lib/format'
import ActionNotice from './ui/ActionNotice.vue'

const { user, isCampusMember, ready, ensureLoaded } = useAuth()

type Dimension = 'practice' | 'rating' | 'checkin'

const loading = ref(true)
const error = ref('')
const data = ref<PracticeRank | null>(null)
const rating = ref<RatingBoard | null>(null)
const checkin = ref<CheckinBoard | null>(null)
const solvers = ref<DailySolversBoard | null>(null)
/** -1 是签到天数榜，0 起是当天第几道题的通过名单。 */
const activeProblem = ref(-1)
const currentProblem = computed(() => solvers.value?.problems[activeProblem.value] ?? null)
const status = ref<SyncStatus | null>(null)
const needsLogin = ref(false)

const FILTER_KEY = 'practice-filters'

interface StoredFilters {
  dimension?: Dimension
  days?: number
  platform?: string
  ratingPlatform?: string
  college?: string
  enrollYear?: number | null
}

function readStoredFilters(): StoredFilters {
  try {
    const raw = localStorage.getItem(FILTER_KEY)
    return raw ? (JSON.parse(raw) as StoredFilters) : {}
  } catch {
    return {}
  }
}

const stored = readStoredFilters()

const dimension = ref<Dimension>(
  stored.dimension === 'rating' || stored.dimension === 'checkin' ? stored.dimension : 'practice',
)
const days = ref(typeof stored.days === 'number' ? stored.days : 1)
const platform = ref<Platform | ''>((stored.platform as Platform | '') ?? '')
const ratingPlatform = ref<Platform>((stored.ratingPlatform as Platform) ?? 'codeforces')
const college = ref(stored.college ?? '')
const enrollYear = ref<number | null>(stored.enrollYear ?? null)
const search = ref('')

function saveFilters() {
  try {
    localStorage.setItem(
      FILTER_KEY,
      JSON.stringify({
        dimension: dimension.value,
        days: days.value,
        platform: platform.value,
        ratingPlatform: ratingPlatform.value,
        college: college.value,
        enrollYear: enrollYear.value,
      }),
    )
  } catch {
    // 存不下就算了，不影响当前这一屏。
  }
}

const dialogEntry = ref<PracticeEntry | null>(null)

const DAY_OPTIONS = [
  { value: 1, label: '今日' },
  { value: 7, label: '最近 7 天' },
  { value: 30, label: '最近 30 天' },
  { value: 90, label: '最近 90 天' },
  { value: 0, label: '历史综合' },
]

const PLATFORM_OPTIONS = [
  { value: '' as const, label: '全部平台' },
  ...(Object.keys(PLATFORM_META) as Platform[]).map((key) => ({
    value: key,
    label: PLATFORM_META[key].label,
  })),
]

const RATING_PLATFORMS = (Object.keys(PLATFORM_META) as Platform[]).map((key) => ({
  value: key,
  label: PLATFORM_META[key].label,
}))

const hasFilters = computed(() => !!college.value || enrollYear.value !== null || !!search.value)

function formatSolvedAt(value: string): string {
  const date = new Date(value)
  return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

let serial = 0
onUnmounted(() => {
  serial++
})

async function load() {
  if (!isCampusMember.value) {
    loading.value = false
    return
  }
  const request = ++serial
  loading.value = true
  error.value = ''
  needsLogin.value = false
  try {
    if (dimension.value === 'rating') {
      const result = await practiceApi.rating(ratingPlatform.value)
      if (request !== serial) return
      rating.value = result
    } else if (dimension.value === 'checkin') {
      const [board, solversBoard] = await Promise.all([dailyApi.checkin(), dailyApi.solvers()])
      if (request !== serial) return
      checkin.value = board
      solvers.value = solversBoard
      activeProblem.value = -1
    } else {
      const [rank, sync] = await Promise.all([
        practiceApi.rank({
          days: days.value,
          platform: platform.value || null,
          college: college.value || null,
          enroll_year: enrollYear.value,
          q: search.value || null,
        }),
        practiceApi.status(),
      ])
      if (request !== serial) return
      data.value = rank
      status.value = sync
    }
  } catch (err) {
    if (request !== serial) return
    if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
      needsLogin.value = true
    } else {
      error.value = err instanceof ApiError ? err.message : '加载失败，请稍后重试'
    }
  } finally {
    if (request === serial) loading.value = false
  }
}

function reload() {
  void load()
}

function clearFilters() {
  college.value = ''
  enrollYear.value = null
  search.value = ''
  reload()
}

function go(path: string) {
  import('astro:transitions/client').then(({ navigate }) => navigate(path))
}

watch([dimension, ratingPlatform, days, platform, college, enrollYear], saveFilters)
watch([dimension, ratingPlatform], load)

let searchTimer: number | undefined
watch(search, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(reload, 300)
})

onMounted(async () => {
  await ensureLoaded()
  await load()
})
</script>

<template>
  <AccessGate
    v-if="ready && !isCampusMember"
    :mode="user ? 'campus' : 'login'"
    title="练习数据与榜单仅对校内成员开放"
  />

  <div v-else class="space-y-4">
    <div class="page-header">
      <div>
        <h1 class="page-title">练习数据</h1>
        <p class="page-subtitle">校内成员练习量、多平台 Rating 与每日一题签到统计</p>
      </div>
      <RefreshButton :busy="loading" @click="reload" />
    </div>

    <!-- 维度 -->
    <div class="segment-tabs" role="tablist" aria-label="榜单维度">
      <button
        v-for="tab in [
          { key: 'practice' as const, label: '练习量' },
          { key: 'rating' as const, label: 'Rating' },
          { key: 'checkin' as const, label: '签到' },
        ]"
        :key="tab.key"
        type="button"
        role="tab"
        :aria-selected="dimension === tab.key"
        class="segment-tab"
        @click="dimension = tab.key"
      >
        {{ tab.label }}
      </button>
    </div>

    <!-- 筛选 -->
    <div v-if="dimension === 'practice'" class="flex flex-wrap items-center gap-2">
      <div class="segment-tabs" role="group" aria-label="时间范围">
        <button
          v-for="option in DAY_OPTIONS"
          :key="option.value"
          type="button"
          class="segment-tab"
          :aria-selected="days === option.value"
          @click="days = option.value; reload()"
        >
          {{ option.label }}
        </button>
      </div>
      <select v-model="platform" aria-label="平台" class="form-select w-auto" @change="reload">
        <option v-for="option in PLATFORM_OPTIONS" :key="option.value" :value="option.value">
          {{ option.label }}
        </option>
      </select>
      <select v-model="college" aria-label="学院" class="form-select w-auto" @change="reload">
        <option value="">全部学院</option>
        <option v-for="name in data?.filters.colleges ?? []" :key="name" :value="name">{{ name }}</option>
      </select>
      <select v-model="enrollYear" aria-label="年级" class="form-select w-auto" @change="reload">
        <option :value="null">全部年级</option>
        <option v-for="year in data?.filters.enroll_years ?? []" :key="year" :value="year">{{ year }} 级</option>
      </select>
      <Input v-model="search" placeholder="姓名或学号" aria-label="搜索姓名或学号" class="w-40" />
      <Button v-if="hasFilters" variant="ghost" size="sm" @click="clearFilters">清除筛选</Button>
    </div>

    <div v-else-if="dimension === 'rating'" class="segment-tabs" role="group" aria-label="平台">
      <button
        v-for="option in RATING_PLATFORMS"
        :key="option.value"
        type="button"
        class="segment-tab"
        :aria-selected="ratingPlatform === option.value"
        @click="ratingPlatform = option.value"
      >
        {{ option.label }}
      </button>
    </div>

    <ActionNotice :message="error" variant="error" />

    <AccessGate
      v-if="needsLogin"
      :mode="user ? 'campus' : 'login'"
      title="练习数据与榜单仅对校内成员开放"
    />

    <!-- 练习量 -->
    <section v-else-if="dimension === 'practice'" class="surface-card overflow-hidden">
      <div class="section-header border-b border-border/50 px-4 py-3">
        <h2 class="section-title">
          <span v-if="data">{{ data.dates[0] }} ~ {{ data.dates[data.dates.length - 1] }}</span>
          <span v-else>加载中</span>
        </h2>
        <span v-if="data" class="text-xs text-muted-foreground">{{ data.entries.length }} 人</span>
      </div>

      <p v-if="loading" class="px-4 py-6 text-sm text-muted-foreground">正在读取…</p>

      <p v-else-if="!data?.entries.length" class="px-4 py-6 text-sm text-muted-foreground">
        <template v-if="hasFilters">没有符合条件的人</template>
        <template v-else>这段时间还没有记录。榜单由后台定时同步，成员绑好账号后就会出现。</template>
      </p>

      <div v-else class="list-divided">
        <div v-for="entry in data.entries" :key="entry.user_id" class="flex items-center gap-3 px-4 py-3">
          <span class="w-6 shrink-0 text-center font-mono text-xs text-muted-foreground">{{ entry.rank }}</span>

          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-baseline gap-x-2">
              <button
                type="button"
                class="truncate text-sm font-medium underline-offset-4 hover:underline"
                :title="`查看 ${entry.display_name} 的资料`"
                @click="dialogEntry = entry"
              >
                <MemberName :name="entry.display_name" :signature="entry.signature" />
              </button>
              <span v-if="formatEnrollYear(entry.enroll_year)" class="shrink-0 text-xs text-muted-foreground">
                {{ formatEnrollYear(entry.enroll_year) }}
              </span>
              <span v-if="entry.class_label" class="text-xs text-muted-foreground">{{ entry.class_label }}</span>
              <span v-else-if="entry.college_name" class="text-xs text-muted-foreground">
                {{ entry.college_name }}<template v-if="entry.major_name"> · {{ entry.major_name }}</template>
              </span>
            </div>
          </div>

          <span class="shrink-0 font-mono text-sm font-semibold">
            {{ entry.total }}<span class="ml-0.5 text-xs font-normal text-muted-foreground">题</span>
          </span>
        </div>
      </div>
    </section>

    <!-- Rating 榜 -->
    <section v-else-if="dimension === 'rating'" class="surface-card overflow-hidden">
      <div class="section-header border-b border-border/50 px-4 py-3">
        <h2 class="section-title">{{ rating?.label ?? '' }} Rating</h2>
        <span v-if="rating?.entries.length" class="text-xs text-muted-foreground">
          共 {{ rating.entries.length }} 个账号
        </span>
      </div>

      <p v-if="loading" class="px-4 py-6 text-sm text-muted-foreground">正在读取…</p>

      <p v-else-if="!rating?.entries.length" class="px-4 py-6 text-sm text-muted-foreground">
        还没有人绑定这个平台的账号，或者 rating 尚未同步（每天一次）。
      </p>

      <div v-else class="list-divided">
        <div
          v-for="entry in rating.entries"
          :key="`${entry.platform}-${entry.identifier}`"
          class="flex items-center gap-3 px-4 py-3"
        >
          <span class="w-6 shrink-0 text-center font-mono text-xs text-muted-foreground">{{ entry.rank }}</span>

          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-baseline gap-x-2">
              <button
                type="button"
                class="truncate text-sm font-medium underline-offset-4 hover:underline"
                :title="`查看 ${entry.display_name} 的资料`"
                @click="go(`/member?id=${entry.user_id}`)"
              >
                <MemberName :name="entry.display_name" :signature="entry.signature" />
              </button>
              <span v-if="formatEnrollYear(entry.enroll_year)" class="shrink-0 text-xs text-muted-foreground">
                {{ formatEnrollYear(entry.enroll_year) }}
              </span>
            </div>
            <p class="truncate text-xs text-muted-foreground">
              <span class="font-mono">{{ entry.identifier }}</span>
              <template v-if="entry.class_label || entry.college_name">
                · {{ entry.class_label || [entry.college_name, entry.major_name].filter(Boolean).join(' · ') }}
              </template>
            </p>
          </div>

          <div class="shrink-0 text-right">
            <span class="font-mono text-sm font-semibold">{{ entry.rating }}</span>
            <p v-if="entry.max_rating && entry.max_rating !== entry.rating" class="font-mono text-xs text-muted-foreground">
              最高 {{ entry.max_rating }}
            </p>
          </div>
        </div>
      </div>
    </section>

    <!-- 签到相关的榜单 -->
    <section v-if="dimension === 'checkin' && solvers" class="surface-card overflow-hidden">
      <div class="flex flex-wrap items-center gap-1.5 border-b border-border/50 px-4 py-2.5" role="tablist" aria-label="签到相关的榜单">
        <button
          type="button"
          role="tab"
          class="choice-button inline-flex items-center gap-1.5"
          :aria-pressed="activeProblem === -1"
          @click="activeProblem = -1"
        >
          签到天数
          <span v-if="checkin?.entries.length" class="font-mono">{{ checkin.total_members }}</span>
        </button>
        <button
          v-for="(problem, index) in solvers.problems"
          :key="problem.key"
          type="button"
          role="tab"
          class="choice-button inline-flex items-center gap-1.5"
          :aria-pressed="activeProblem === index"
          @click="activeProblem = index"
        >
          <span class="font-mono">{{ problem.band }}</span>
          <span class="font-mono">{{ problem.key }}</span>
          <span v-if="problem.entries.length" class="font-mono">{{ problem.entries.length }}</span>
        </button>
      </div>

      <!-- 签到天数 -->
      <div v-if="activeProblem === -1">
        <p v-if="loading" class="px-4 py-6 text-sm text-muted-foreground">正在读取…</p>
        <p v-else-if="!checkin?.entries.length" class="px-4 py-6 text-sm text-muted-foreground">
          还没有人签到。做对当天的每日一题里任意一道就算签到。
        </p>
        <div v-else class="list-divided">
          <div v-for="entry in checkin.entries" :key="entry.user_id" class="flex items-center gap-3 px-4 py-3">
            <span class="w-6 shrink-0 text-center font-mono text-xs text-muted-foreground">{{ entry.rank }}</span>
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-baseline gap-x-2">
                <button
                  type="button"
                  class="truncate text-sm font-medium underline-offset-4 hover:underline"
                  :title="`查看 ${entry.display_name} 的资料`"
                  @click="go(`/member?id=${entry.user_id}`)"
                >
                  <MemberName :name="entry.display_name" :signature="entry.signature" />
                </button>
                <span v-if="formatEnrollYear(entry.enroll_year)" class="shrink-0 text-xs text-muted-foreground">
                  {{ formatEnrollYear(entry.enroll_year) }}
                </span>
                <span v-if="entry.class_label" class="truncate text-xs text-muted-foreground">{{ entry.class_label }}</span>
              </div>
            </div>
            <div class="shrink-0 text-right">
              <span class="font-mono text-sm font-semibold">{{ entry.streak }}</span>
              <span class="ml-0.5 text-xs text-muted-foreground">天</span>
              <p v-if="entry.days > entry.streak" class="font-mono text-xs text-muted-foreground">累计 {{ entry.days }}</p>
            </div>
          </div>
        </div>
      </div>

      <!-- 某道题的通过名单 -->
      <div v-else-if="currentProblem">
        <div class="flex flex-wrap items-baseline gap-x-2 gap-y-1 border-b border-border/50 px-4 py-3">
          <span class="text-sm font-medium">{{ currentProblem.name || currentProblem.key }}</span>
          <a :href="currentProblem.url" target="_blank" rel="noreferrer" class="font-mono text-xs text-muted-foreground hover:text-foreground">
            {{ currentProblem.key }}
          </a>
          <span v-if="currentProblem.rating" class="font-mono text-xs text-muted-foreground">{{ currentProblem.rating }} 分</span>
          <span class="ml-auto text-xs text-muted-foreground">{{ currentProblem.entries.length }} 人通过</span>
        </div>

        <p v-if="!currentProblem.entries.length" class="px-4 py-4 text-sm text-muted-foreground">还没有人通过</p>

        <div v-else class="list-divided">
          <div v-for="entry in currentProblem.entries" :key="entry.user_id" class="flex items-center gap-3 px-4 py-2.5">
            <span class="w-6 shrink-0 text-center font-mono text-xs text-muted-foreground">{{ entry.rank }}</span>
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-baseline gap-x-2">
                <button
                  type="button"
                  class="truncate text-sm font-medium underline-offset-4 hover:underline"
                  :title="`查看 ${entry.display_name} 的资料`"
                  @click="go(`/member?id=${entry.user_id}`)"
                >
                  <MemberName :name="entry.display_name" :signature="entry.signature" />
                </button>
                <span v-if="formatEnrollYear(entry.enroll_year)" class="shrink-0 text-xs text-muted-foreground">
                  {{ formatEnrollYear(entry.enroll_year) }}
                </span>
                <span v-if="entry.class_label" class="truncate text-xs text-muted-foreground">{{ entry.class_label }}</span>
              </div>
            </div>
            <span class="shrink-0 font-mono text-xs text-muted-foreground">{{ formatSolvedAt(entry.solved_at) }}</span>
          </div>
        </div>
      </div>
    </section>

    <p v-if="dimension === 'checkin' && solvers?.problems.length" class="text-xs text-muted-foreground">
      时间是后台同步发现的时间，每 5 分钟一批；同一批内的先后分不出来。
    </p>

    <ActionNotice
      v-if="dimension === 'practice' && status?.errors.length"
      :message="`部分账号同步失败：${status.errors.join('；')}`"
      variant="error"
    />

    <!-- 成员资料弹窗 -->
    <MemberDialog v-if="dialogEntry" :user-id="dialogEntry.user_id" @close="dialogEntry = null" />
  </div>
</template>
