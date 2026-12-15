<script setup lang="ts">
/**
 * 成员资料的内容。被两个地方复用：
 *
 * * `/member?id=N` 页面
 * * 榜单里点名字弹出的窗口
 *
 * 身份与联系方式来自 `/users/{id}`，练习数据来自 `/practice/members/{id}`。
 * 两块分开取：联系方式是权限收得很紧的数据，练习统计给所有校内成员看。
 */
import MemberName from './MemberName.vue'
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { AlertCircle, ExternalLink, Loader2 } from 'lucide-vue-next'
import HonorArchive from './HonorArchive.vue'
import AdminMemberPanel from './AdminMemberPanel.vue'
import MemberContactsCard from './MemberContactsCard.vue'
import PracticeWall from './PracticeWall.vue'
import RatingHistoryChart from './RatingHistoryChart.vue'
import SolvedBreakdown from './SolvedBreakdown.vue'
import { Alert } from './ui/alert'
import { Card, CardContent, CardHeader, CardTitle } from './ui/card'
import { Separator } from './ui/separator'
import {
  ApiError,
  PLATFORM_META,
  practiceApi,
  usersApi,
  type MemberDetail,
  type MemberPlatformStats,
  type MemberProfileStats,
  type Platform,
  type RatingHistoryEntry,
} from '../lib/api'
import { useAuth } from '../lib/auth'
import { formatEnrollYear } from '../lib/format'
import { platformRatingColor } from '../lib/rating'

const props = defineProps<{ userId: number }>()

const { user, isAdmin, ensureLoaded } = useAuth()

const loading = ref(true)
const error = ref('')
const member = ref<MemberDetail | null>(null)
const stats = ref<MemberProfileStats | null>(null)
/** Codeforces 账号的 Rating 历史，按 account_id 索引。 */
const ratingHistory = ref<Record<number, RatingHistoryEntry[]>>({})
const ratingHistoryError = ref<Record<number, string>>({})

/** 平台账号的站内主页。各平台路径不同，统一在这里映射。 */
function profileUrl(platform: Platform, identifier: string): string | null {
  switch (platform) {
    case 'codeforces':
      return `https://codeforces.com/profile/${identifier}`
    case 'atcoder':
      return `https://atcoder.jp/users/${identifier}`
    case 'luogu':
      return `https://www.luogu.com.cn/user/${identifier}`
    case 'nowcoder':
      return `https://ac.nowcoder.com/acm/contest/profile/${identifier}`
    default:
      return null
  }
}

/** Rating 徽标的配色：按平台自己的分段色，没有分段色的平台用中性样式。 */
function ratingStyle(platform: MemberPlatformStats) {
  const color = platformRatingColor(platform.platform, platform.rating)
  return color ? { color, borderColor: `${color}55` } : {}
}

let memberRequest = 0
onUnmounted(() => {
  memberRequest++
})

async function loadRatingHistories(
  platforms: MemberPlatformStats[],
  request: number,
): Promise<void> {
  const cfAccounts = platforms.filter(
    (item) => item.platform === 'codeforces' && item.verified && item.rating != null,
  )
  await Promise.all(
    cfAccounts.map(async (item) => {
      try {
        const result = await practiceApi.ratingHistory(item.account_id)
        if (request !== memberRequest) return
        ratingHistory.value = { ...ratingHistory.value, [item.account_id]: result.entries }
      } catch (err) {
        if (request !== memberRequest) return
        ratingHistoryError.value = {
          ...ratingHistoryError.value,
          [item.account_id]: err instanceof ApiError ? err.message : '读取失败',
        }
      }
    }),
  )
}

async function load(id: number) {
  const request = ++memberRequest
  member.value = null
  stats.value = null
  ratingHistory.value = {}
  ratingHistoryError.value = {}
  if (!id) {
    error.value = '缺少成员编号'
    loading.value = false
    return
  }

  loading.value = true
  error.value = ''
  try {
    const [info, profileStats] = await Promise.all([
      usersApi.detail(id),
      practiceApi.member(id),
    ])
    if (request !== memberRequest) return
    member.value = info
    stats.value = profileStats
    loading.value = false
    // Rating 历史要多问一次 Codeforces，放到资料主体出来之后再慢慢补。
    void loadRatingHistories(profileStats.platforms, request)
  } catch (err) {
    if (request === memberRequest) {
      error.value = err instanceof ApiError ? err.message : '加载失败'
    }
  } finally {
    if (request === memberRequest) loading.value = false
  }
}

watch(() => props.userId, load, { immediate: true })

// 要知道自己是不是管理员，才能决定显不显示那一块。
onMounted(() => ensureLoaded())
</script>

<template>
  <div class="space-y-4">
    <Alert v-if="error" variant="destructive" class="flex items-start gap-2">
      <AlertCircle class="h-4 w-4 shrink-0 translate-y-0.5" />
      <span class="text-sm">{{ error }}</span>
    </Alert>

    <div v-if="loading" class="flex items-center gap-2 py-8 text-sm text-muted-foreground">
      <Loader2 class="h-4 w-4 animate-spin" />
      正在读取…
    </div>

    <template v-else-if="member">
      <!-- 身份 -->
      <div class="space-y-1">
        <div class="flex flex-wrap items-baseline gap-2">
          <span class="text-lg font-semibold tracking-tight">
            <MemberName :name="member.display_name" :signature="member.signature" />
          </span>
          <span class="font-mono text-xs text-muted-foreground">{{ member.student_id }}</span>
          <span v-if="formatEnrollYear(member.enroll_year)" class="text-xs text-muted-foreground">
            {{ formatEnrollYear(member.enroll_year) }}
          </span>
          <span
            class="rounded border border-border/40 px-1.5 py-0.5 text-[10px] text-muted-foreground"
          >
            {{ member.role === 'admin' ? '管理员' : member.role === 'root' ? 'root' : '成员' }}
          </span>
        </div>
        <p
          v-if="member.college_name || member.major_name || member.class_label"
          class="text-xs text-muted-foreground"
        >
          <!-- 班级简称里已含学院和专业，不再重复。 -->
          {{ member.class_label || [member.college_name, member.major_name].filter(Boolean).join(' · ') }}
        </p>
      </div>

      <!-- 站内私信可以在此接入，以成员 ID 为收件人，与外部联系方式是否展示无关。 -->
      <slot name="member-actions" :recipient-id="member.id">
        <a
          v-if="user?.id === member.id"
          href="/me#contact-settings"
          class="inline-flex min-h-11 items-center rounded-md px-2 text-sm font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >管理联系方式</a>
      </slot>
      <MemberContactsCard v-if="member.contacts" :key="member.id" :contacts="member.contacts" />

      <!-- 练习概览 -->
      <Card v-if="stats">
        <CardContent class="grid grid-cols-2 gap-x-4 gap-y-4 p-4 sm:grid-cols-4">
          <div>
            <p class="text-xs text-muted-foreground">累计过题</p>
            <p class="mt-1 font-mono text-xl font-semibold tabular-nums">{{ stats.total }}</p>
            <p class="text-[11px] text-muted-foreground">
              今日 {{ stats.today }} · 7 天 {{ stats.week }} · 30 天 {{ stats.month }}
            </p>
          </div>
          <div>
            <p class="text-xs text-muted-foreground">连续刷题</p>
            <p class="mt-1 font-mono text-xl font-semibold tabular-nums">
              {{ stats.streak }}
              <span class="text-xs font-normal text-muted-foreground">天</span>
            </p>
            <p class="text-[11px] text-muted-foreground">最长 {{ stats.longest_streak }} 天</p>
          </div>
          <div>
            <p class="text-xs text-muted-foreground">活跃天数</p>
            <p class="mt-1 font-mono text-xl font-semibold tabular-nums">{{ stats.active_days }}</p>
            <p class="text-[11px] text-muted-foreground">
              {{ stats.last_active ? `最近 ${stats.last_active}` : '还没有记录' }}
            </p>
          </div>
          <div>
            <p class="text-xs text-muted-foreground">近 7 天排名</p>
            <p class="mt-1 font-mono text-xl font-semibold tabular-nums">
              <template v-if="stats.rank_week">
                {{ stats.rank_week }}
                <span class="text-xs font-normal text-muted-foreground">
                  / {{ stats.rank_week_total }}
                </span>
              </template>
              <span v-else class="text-base font-normal text-muted-foreground">未上榜</span>
            </p>
            <p class="text-[11px] text-muted-foreground">
              <template v-if="stats.rank_all">
                历史第 {{ stats.rank_all }} / {{ stats.rank_all_total }}
              </template>
              <template v-else>历史未上榜</template>
            </p>
          </div>
        </CardContent>
      </Card>

      <!-- 练习砖墙 -->
      <Card v-if="stats">
        <CardHeader class="pb-3">
          <div class="flex items-baseline justify-between gap-2">
            <CardTitle class="text-sm font-medium">练习砖墙</CardTitle>
            <span class="text-xs text-muted-foreground">最近一年</span>
          </div>
        </CardHeader>
        <CardContent>
          <PracticeWall :days="stats.wall" />
        </CardContent>
      </Card>

      <!-- 平台账号与 Rating 历史 -->
      <Card v-if="stats">
        <CardHeader class="pb-3">
          <CardTitle class="text-sm font-medium">平台账号</CardTitle>
        </CardHeader>
        <CardContent class="p-4 pt-0">
          <div v-if="!stats.platforms.length" class="text-sm text-muted-foreground">
            还没有绑定任何平台账号
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="platform in stats.platforms"
              :key="platform.account_id"
              class="rounded-lg border border-border/50 p-3"
            >
              <div class="flex flex-wrap items-center gap-2">
                <span class="text-sm font-medium">
                  {{ PLATFORM_META[platform.platform].label }}
                </span>
                <span class="font-mono text-xs text-muted-foreground">
                  {{ platform.identifier }}
                </span>
                <a
                  v-if="profileUrl(platform.platform, platform.identifier)"
                  :href="profileUrl(platform.platform, platform.identifier)!"
                  target="_blank"
                  rel="noreferrer"
                  class="inline-flex items-center gap-0.5 text-xs text-primary hover:underline"
                >
                  主页
                  <ExternalLink class="h-3 w-3" />
                </a>
                <span
                  v-if="platform.rating"
                  class="ml-auto rounded border border-border/50 px-1.5 py-0.5 font-mono text-[11px]"
                  :style="ratingStyle(platform)"
                >
                  {{ platform.rating }}
                  <span
                    v-if="platform.max_rating && platform.max_rating !== platform.rating"
                    class="opacity-70"
                  >
                    / {{ platform.max_rating }}
                  </span>
                </span>
              </div>

              <div class="mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-muted-foreground">
                <span>已过 {{ platform.solved_count }} 题</span>
                <span>活跃 {{ platform.active_days }} 天</span>
                <span v-if="platform.last_active">最近 {{ platform.last_active }}</span>
                <span v-if="!platform.verified">未验证</span>
                <span v-if="platform.sync_flag === 'privacy'">隐私保护</span>
                <span v-if="platform.sync_flag === 'unverified'">未实名</span>
              </div>

              <div v-if="ratingHistory[platform.account_id]?.length" class="mt-3">
                <RatingHistoryChart :entries="ratingHistory[platform.account_id]!" />
              </div>
              <p
                v-else-if="ratingHistoryError[platform.account_id]"
                class="mt-2 text-[11px] text-muted-foreground"
              >
                Rating 历史暂时读不到：{{ ratingHistoryError[platform.account_id] }}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      <!-- 解题分布（cfviz 风格）。难度/标签只有 Codeforces 有元信息；平台分布所有平台都算 -->
      <Card v-if="stats && (stats.solved.total > 0 || stats.solved.by_platform.length > 0)">
        <CardHeader class="pb-3">
          <div class="flex items-baseline justify-between gap-2">
            <CardTitle class="text-sm font-medium">解题分布</CardTitle>
            <span class="text-xs text-muted-foreground">
              <template v-if="stats.solved.total > 0">
                Codeforces 共 {{ stats.solved.total }} 题
              </template>
              <template v-else>各平台已过题数</template>
            </span>
          </div>
        </CardHeader>
        <CardContent>
          <SolvedBreakdown :solved="stats.solved" />
        </CardContent>
      </Card>

      <!-- 每日一题记录 -->
      <Card v-if="stats">
        <CardHeader class="pb-3">
          <div class="flex flex-wrap items-baseline justify-between gap-2">
            <CardTitle class="text-sm font-medium">每日一题</CardTitle>
            <span class="text-xs text-muted-foreground">
              签到 {{ stats.checkin_days }} 天
              <template v-if="stats.checkin_streak > 0"> · 连续 {{ stats.checkin_streak }} 天</template>
            </span>
          </div>
        </CardHeader>
        <CardContent class="p-0">
          <div v-if="!stats.daily_recent.length" class="p-4 text-sm text-muted-foreground">
            还没有做对过每日一题
          </div>
          <div v-else class="divide-y divide-border/40">
            <div
              v-for="item in stats.daily_recent"
              :key="`${item.day}-${item.key}`"
              class="flex items-center gap-2 px-4 py-2 text-xs"
            >
              <span class="w-12 shrink-0 font-mono text-muted-foreground">
                {{ item.day.slice(5) }}
              </span>
              <a
                :href="item.url"
                target="_blank"
                rel="noreferrer"
                class="min-w-0 flex-1 truncate underline-offset-4 transition-colors hover:text-primary hover:underline"
              >
                <span class="mr-1 font-mono text-muted-foreground">{{ item.key }}</span>
                {{ item.name || '（题名待抓取）' }}
              </a>
              <span v-if="item.rating" class="shrink-0 font-mono text-[11px] text-muted-foreground">
                {{ item.rating }}
              </span>
            </div>
          </div>
        </CardContent>
      </Card>

      <div class="rounded-lg border bg-card p-4"><HonorArchive :user-id="member.id" /></div>

      <Separator />
      <p class="text-xs text-muted-foreground">练习数据由后台定时同步，不是实时值</p>

      <!--
        管理员才看得到的一段。普通成员这里什么都不显示，后端也不会把
        这些数据发给他们。
      -->
      <AdminMemberPanel v-if="isAdmin" :user-id="member.id" />
    </template>
  </div>
</template>
