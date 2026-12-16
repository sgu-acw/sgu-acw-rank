<script setup lang="ts">
/**
 * 首页的个人数据面板。
 *
 * 所有核心数字一次请求拿齐（/practice/dashboard），同时以非阻塞方式并行拉取
 * 近期进行中的集训和开放中的线下赛报名，方便成员一眼看到待办活动。
 */
import MemberName from './MemberName.vue'
import { onMounted, ref } from 'vue'
import { Button } from './ui/button'
import {
  ApiError,
  LEARN_LOCAL,
  campApi,
  practiceApi,
  signupApi,
  type CampSummary,
  type Dashboard,
  type DashboardAccount,
  type SignupSummary,
} from '../lib/api'
import { learningApi } from '../lib/learning/api'
import { useAuth } from '../lib/auth'
import { formatEnrollYear } from '../lib/format'
import WorkshopStatusCard from './WorkshopStatusCard.vue'
import DailyProblem from './DailyProblem.vue'
import PracticeWall from './PracticeWall.vue'

const { user, isExternal, isCampusMember, ensureLoaded } = useAuth()

const loading = ref(true)
const error = ref('')
const data = ref<Dashboard | null>(null)
const activeCamps = ref<CampSummary[]>([])
const openSignups = ref<SignupSummary[]>([])

/** 校外账号的学习概览（题库已过题数 / 总题数 / 累计提交次数）。 */
const externalStats = ref<{ solved: number; total: number; runs: number } | null>(null)

/** 砖墙用的每日数据。旧后端没有 wall 字段时退回 30 天，不至于空白。 */
const wallDays = ref<Dashboard['days']>([])

function accountWarning(account: DashboardAccount): string | null {
  if (!account.verified) return '待验证'
  if (account.sync_flag === 'privacy') return '隐私保护'
  if (account.sync_flag === 'unverified') return '未实名'
  if ((account.consecutive_failures ?? 0) >= 3) return '同步异常'
  return null
}

function go(path: string) {
  import('astro:transitions/client').then(({ navigate }) => navigate(path))
}

const publicLinks = [
  ...(LEARN_LOCAL
    ? [
        { href: '/learn', title: '在线题库', desc: '浏览器内直接编写、运行与评测算法题' },
        { href: '/ide', title: '云端 IDE', desc: '免配置在线编写和运行 C++ / Python' },
      ]
    : []),
  { href: '/problems', title: '专题题单', desc: '按专题整理经典训练题目' },
  { href: '/honors', title: '荣誉殿堂', desc: '历届算法竞赛获奖记录展示' },
  { href: '/blog', title: '博客与公告', desc: '公开学习笔记、题解分享与站点公告' },
  { href: '/nav', title: '导航与资源', desc: '常用 OJ 平台、学习百科与开发工具' },
]

const externalLinks = [
  { href: '/problems', title: '专题题单', desc: '查看公开题单与本地题库进度' },
  { href: '/honors', title: '荣誉殿堂', desc: '历届算法竞赛获奖记录' },
  { href: '/blog', title: '博客与公告', desc: '学习文章与题解分享' },
  { href: '/nav', title: '导航与资源', desc: '常用 OJ 平台与算法资料' },
]

async function load() {
  loading.value = true
  error.value = ''

  // 未登录访客不发起任何校内鉴权接口，直接展示开放学习首页。
  if (!user.value) {
    data.value = null
    activeCamps.value = []
    openSignups.value = []
    externalStats.value = null
    loading.value = false
    return
  }

  // 校外账号只加载个人题库学习进度，不触碰校内练习/集训/报名接口。
  if (isExternal.value) {
    data.value = null
    activeCamps.value = []
    openSignups.value = []
    if (LEARN_LOCAL) {
      const [problemsRes, progressRes, runsRes] = await Promise.allSettled([
        learningApi.list(),
        learningApi.progress(),
        learningApi.runs(),
      ])
      const total = problemsRes.status === 'fulfilled' ? problemsRes.value.length : 0
      const solved = progressRes.status === 'fulfilled' ? progressRes.value.solved_problem_ids.length : 0
      const runs = runsRes.status === 'fulfilled' ? runsRes.value.length : 0
      externalStats.value = { solved, total, runs }
    } else {
      externalStats.value = null
    }
    loading.value = false
    return
  }

  // 校内成员完整工作台。
  const tasks = [
    practiceApi.dashboard(),
    campApi.list(),
    signupApi.list(),
  ] as const

  const [dashRes, campsRes, signupsRes] = await Promise.allSettled(tasks)

  if (dashRes.status === 'fulfilled') {
    data.value = dashRes.value
    wallDays.value = dashRes.value.wall?.length ? dashRes.value.wall : dashRes.value.days
  } else {
    const err = dashRes.reason
    if (err instanceof ApiError && err.status === 401) {
      data.value = null
    } else {
      error.value = err instanceof ApiError ? err.message : '加载失败'
    }
  }

  if (campsRes.status === 'fulfilled') {
    activeCamps.value = campsRes.value.filter((c) => !c.ended).slice(0, 3)
  }
  if (signupsRes.status === 'fulfilled') {
    openSignups.value = signupsRes.value.filter((s) => s.status === 'open').slice(0, 3)
  }

  loading.value = false
}

onMounted(async () => {
  await ensureLoaded()
  await load()
})
</script>

<template>
  <div class="space-y-6">
    <p v-if="loading" class="py-10 text-sm text-muted-foreground">正在读取…</p>

    <!-- 未登录：开放学习入口 -->
    <template v-else-if="!user">
      <header class="page-header">
        <div class="min-w-0">
          <h1 class="page-title">算法竞赛工作坊</h1>
          <p class="page-subtitle max-w-2xl">
            面向算法竞赛学习的开放训练平台。浏览每日一题、专题题单、荣誉殿堂与博客文章；校外访客也可免邀请码注册，在线刷题并保存个人提交记录。
          </p>
        </div>
        <div class="flex shrink-0 flex-wrap gap-2">
          <Button @click="go('/login')">登录</Button>
          <Button variant="outline" @click="go('/register?channel=external')">校外人员注册</Button>
        </div>
      </header>

      <DailyProblem compact />

      <section class="surface-card list-divided" aria-label="公开栏目">
        <a
          v-for="link in publicLinks"
          :key="link.href"
          :href="link.href"
          class="row-action flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-4 py-3"
        >
          <span class="text-sm font-medium">{{ link.title }}</span>
          <span class="text-xs text-muted-foreground">{{ link.desc }}</span>
        </a>
      </section>
    </template>

    <!-- 校外账号 -->
    <template v-else-if="isExternal">
      <header class="page-header">
        <div class="min-w-0">
          <h1 class="page-title">
            <MemberName :name="user.display_name" :signature="user.signature" />
            <span class="ml-1.5 text-sm font-normal text-muted-foreground">校外账号</span>
          </h1>
          <p class="page-subtitle">已开放题库云端保存、云端 IDE、每日一题与公开题单</p>
        </div>
        <div class="flex flex-wrap gap-2">
          <Button v-if="LEARN_LOCAL" size="sm" @click="go('/learn')">进入题库</Button>
          <Button v-if="LEARN_LOCAL" size="sm" variant="outline" @click="go('/ide')">云端 IDE</Button>
          <Button size="sm" variant="ghost" @click="go('/me')">个人设置</Button>
        </div>
      </header>

      <section v-if="LEARN_LOCAL && externalStats" class="surface-card grid grid-cols-2 gap-4 p-4 sm:grid-cols-3">
        <div>
          <p class="stat-label">题库已通过</p>
          <p class="stat-value">
            {{ externalStats.solved }}
            <span class="text-sm font-normal text-muted-foreground">/ {{ externalStats.total }}</span>
          </p>
        </div>
        <div>
          <p class="stat-label">云端提交记录</p>
          <p class="stat-value">{{ externalStats.runs }}</p>
        </div>
        <div class="col-span-2 sm:col-span-1">
          <p class="stat-label">账号范围</p>
          <p class="mt-1 text-sm text-muted-foreground">基础学习与公开功能</p>
        </div>
      </section>

      <DailyProblem compact />

      <section class="surface-card list-divided" aria-label="公开栏目">
        <a
          v-for="link in externalLinks"
          :key="link.href"
          :href="link.href"
          class="row-action flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-4 py-3"
        >
          <span class="text-sm font-medium">{{ link.title }}</span>
          <span class="text-xs text-muted-foreground">{{ link.desc }}</span>
        </a>
      </section>
    </template>

    <!-- 校内成员 -->
    <template v-else-if="isCampusMember">
      <div
        v-if="error"
        class="flex flex-wrap items-center justify-between gap-2 rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive"
      >
        <span>{{ error }}</span>
        <Button size="sm" variant="outline" @click="load">重试</Button>
      </div>

      <template v-if="data">
        <header class="page-header">
          <div class="min-w-0">
            <h1 class="page-title">
              <MemberName :name="user.display_name" :signature="user.signature" />
              <span v-if="formatEnrollYear(user.enroll_year)" class="ml-1.5 text-sm font-normal text-muted-foreground">
                {{ formatEnrollYear(user.enroll_year) }}
              </span>
            </h1>
            <p v-if="(data.practice_streak ?? 0) > 0" class="page-subtitle">连续刷题 {{ data.practice_streak }} 天</p>
          </div>
          <div class="flex flex-wrap gap-2">
            <Button v-if="LEARN_LOCAL" size="sm" variant="outline" @click="go('/learn')">题库</Button>
            <Button v-if="LEARN_LOCAL" size="sm" variant="ghost" @click="go('/ide')">云端 IDE</Button>
            <Button size="sm" variant="ghost" @click="go('/me')">个人设置</Button>
          </div>
        </header>

        <div class="grid gap-5 lg:grid-cols-[minmax(0,1.55fr)_minmax(18rem,0.85fr)]">
          <section class="min-w-0 space-y-5">
            <DailyProblem compact />

            <div class="grid grid-cols-2 gap-4 border-y border-border/60 py-4 sm:grid-cols-4">
              <div>
                <p class="stat-label">今日完成</p>
                <p class="stat-value">{{ data.today }}</p>
              </div>
              <div>
                <p class="stat-label">最近 7 天</p>
                <p class="stat-value">{{ data.week }}</p>
              </div>
              <div>
                <p class="stat-label">最近 30 天</p>
                <p class="stat-value">{{ data.total }}</p>
              </div>
              <div>
                <p class="stat-label">7 天排名</p>
                <p class="stat-value">
                  <template v-if="data.practice_rank">
                    {{ data.practice_rank }}
                    <span class="text-sm font-normal text-muted-foreground">/ {{ data.practice_total }}</span>
                  </template>
                  <span v-else class="text-base font-normal text-muted-foreground">未上榜</span>
                </p>
              </div>
            </div>

            <section class="space-y-3">
              <div class="section-header">
                <h2 class="section-title">练习砖墙 · 最近一年</h2>
                <a href="/members" class="text-xs text-muted-foreground hover:text-foreground">成员名录</a>
              </div>
              <PracticeWall :days="wallDays" />
              <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted-foreground">
                <span>活跃 <span class="font-mono text-foreground">{{ data.active_days ?? 0 }}</span> 天</span>
                <span>最长连续 <span class="font-mono text-foreground">{{ data.longest_streak ?? 0 }}</span> 天</span>
                <span>累计 <span class="font-mono text-foreground">{{ data.total_all ?? 0 }}</span> 题</span>
                <a href="/practice" class="ml-auto hover:text-foreground">完整榜单</a>
              </div>
            </section>
          </section>

          <aside class="min-w-0 space-y-5">
            <WorkshopStatusCard />

            <section v-if="activeCamps.length > 0 || openSignups.length > 0" class="space-y-2">
              <h2 class="section-title">近期活动</h2>
              <div class="surface-card list-divided">
                <a
                  v-for="camp in activeCamps"
                  :key="`camp-${camp.id}`"
                  :href="`/camp?id=${camp.id}`"
                  class="row-action flex items-baseline justify-between gap-3 px-3 py-2.5 text-sm"
                >
                  <span class="min-w-0 truncate font-medium">{{ camp.name }}</span>
                  <span class="shrink-0 text-xs text-muted-foreground">
                    {{ camp.started ? '进行中' : '即将开始' }} · {{ camp.problem_count }} 题
                  </span>
                </a>
                <a
                  v-for="s in openSignups"
                  :key="`signup-${s.id}`"
                  :href="`/signup?id=${s.id}`"
                  class="row-action flex items-baseline justify-between gap-3 px-3 py-2.5 text-sm"
                >
                  <span class="min-w-0 truncate font-medium">{{ s.name }}</span>
                  <span class="shrink-0 text-xs text-muted-foreground">
                    {{ s.my_entry ? '已报名' : '报名中' }} · {{ s.entry_count }} 人
                  </span>
                </a>
              </div>
            </section>

            <section class="space-y-2">
              <div class="section-header">
                <h2 class="section-title">平台账号</h2>
                <a href="/me" class="text-xs text-muted-foreground hover:text-foreground">管理</a>
              </div>
              <div class="surface-card">
                <div v-if="!data.accounts.length" class="space-y-2.5 p-4 text-sm text-muted-foreground">
                  <p>还没有绑定 OJ 账号，绑定后即可自动统计刷题进度。</p>
                  <Button size="sm" variant="outline" @click="go('/me')">去绑定账号</Button>
                </div>
                <div v-else class="list-divided">
                  <div
                    v-for="account in data.accounts"
                    :key="`${account.platform}-${account.identifier}`"
                    class="flex flex-wrap items-center gap-x-2 gap-y-1 px-3 py-2.5 text-sm"
                  >
                    <span class="font-medium">{{ account.label }}</span>
                    <span class="font-mono text-xs text-muted-foreground">{{ account.identifier }}</span>
                    <span v-if="account.rating" class="font-mono text-xs text-muted-foreground">
                      {{ account.rating }}
                      <template v-if="account.max_rating && account.max_rating !== account.rating">
                        / {{ account.max_rating }}
                      </template>
                    </span>
                    <a
                      v-if="accountWarning(account)"
                      href="/me"
                      :title="account.last_error || accountWarning(account) || undefined"
                      class="ml-auto text-xs text-amber-700 dark:text-amber-400"
                    >
                      {{ accountWarning(account) }}
                    </a>
                  </div>
                </div>
              </div>
            </section>
          </aside>
        </div>
      </template>
    </template>
  </div>
</template>
