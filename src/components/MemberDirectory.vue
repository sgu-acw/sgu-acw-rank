<script setup lang="ts">
/**
 * 成员名录 `/members`。
 *
 * 之前想找某个人的资料，只能先去练习榜翻，而且没记录的人根本翻不到。
 * 这里把全部在职校内成员列出来（没数据的也显示 0），支持按姓名/学号、
 * 年级、学院筛选，点一行进完整画像 `/member?id=N`。
 */
import MemberName from './MemberName.vue'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { AlertCircle, Loader2, RefreshCw, Search, Users, X } from 'lucide-vue-next'
import AccessGate from './AccessGate.vue'
import { Alert } from './ui/alert'
import { Button } from './ui/button'
import { Card, CardContent } from './ui/card'
import { Input } from './ui/input'
import { ApiError, practiceApi, type MemberDirectory } from '../lib/api'
import { useAuth } from '../lib/auth'
import { formatEnrollYear } from '../lib/format'
import { PLATFORM_SHORT_LABEL, platformRatingColor } from '../lib/rating'

const { user, isCampusMember, ready, ensureLoaded } = useAuth()

const loading = ref(true)
const error = ref('')
const needsLogin = ref(false)
const data = ref<MemberDirectory | null>(null)

const q = ref('')
const college = ref('')
const enrollYear = ref<number | null>(null)

const hasFilters = computed(() => !!q.value.trim() || !!college.value || enrollYear.value !== null)

let requestSeq = 0
onUnmounted(() => {
  requestSeq++
})

async function load() {
  if (!isCampusMember.value) {
    loading.value = false
    return
  }
  const request = ++requestSeq
  loading.value = true
  error.value = ''
  needsLogin.value = false
  try {
    const result = await practiceApi.members({
      q: q.value.trim() || null,
      college: college.value || null,
      enroll_year: enrollYear.value,
    })
    if (request !== requestSeq) return
    data.value = result
  } catch (err) {
    if (request !== requestSeq) return
    if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
      needsLogin.value = true
    } else {
      error.value = err instanceof ApiError ? err.message : '加载失败，请稍后重试'
    }
  } finally {
    if (request === requestSeq) loading.value = false
  }
}

let searchTimer: number | undefined
function onSearchInput() {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => void load(), 300)
}

/** Rating 徽标的配色：按平台自己的分段色，没有分段色的平台用中性样式。 */
function ratingStyle(platform: 'codeforces' | 'atcoder' | 'luogu' | 'nowcoder', rating: number | null) {
  const color = platformRatingColor(platform, rating)
  return color ? { color, borderColor: `${color}55` } : {}
}

function clearFilters() {
  q.value = ''
  college.value = ''
  enrollYear.value = null
  void load()
}

onMounted(async () => {
  await ensureLoaded()
  await load()
})
</script>

<template>
  <AccessGate
    v-if="ready && !isCampusMember"
    :mode="user ? 'campus' : 'login'"
    title="成员名录仅对校内成员开放"
  />

  <div v-else class="space-y-4">
    <div class="page-header">
      <div>
        <h1 class="page-title">成员名录</h1>
        <p class="page-subtitle">全部校内成员的练习概览，点名字进入完整画像</p>
      </div>
      <Button variant="outline" size="sm" :disabled="loading" @click="load">
        <RefreshCw class="mr-1.5 h-3.5 w-3.5" :class="loading && 'animate-spin'" />
        刷新
      </Button>
    </div>

    <!-- 筛选 -->
    <div class="grid gap-2 sm:grid-cols-[minmax(0,1fr)_10rem_10rem_auto]">
      <div class="relative">
        <Search class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          v-model="q"
          placeholder="搜索姓名或学号"
          aria-label="搜索姓名或学号"
          class="pl-9"
          @input="onSearchInput"
          @keyup.enter="load"
        />
      </div>
      <select
        v-model="enrollYear"
        aria-label="年级"
        class="form-select"
        @change="load"
      >
        <option :value="null">全部年级</option>
        <option v-for="year in data?.filters.enroll_years ?? []" :key="year" :value="year">
          {{ year }} 级
        </option>
      </select>
      <select v-model="college" aria-label="学院" class="form-select" @change="load">
        <option value="">全部学院</option>
        <option v-for="name in data?.filters.colleges ?? []" :key="name" :value="name">
          {{ name }}
        </option>
      </select>
      <Button v-if="hasFilters" variant="ghost" class="sm:justify-self-start" @click="clearFilters">
        <X class="mr-1.5 h-4 w-4" />
        清除筛选
      </Button>
    </div>

    <Alert v-if="error" variant="destructive" class="flex items-start gap-2">
      <AlertCircle class="h-4 w-4 shrink-0 translate-y-0.5" />
      <span class="text-sm">{{ error }}</span>
    </Alert>

    <AccessGate
      v-if="needsLogin"
      :mode="user ? 'campus' : 'login'"
      title="成员名录仅对校内成员开放"
    />

    <Card v-else>
      <CardContent class="p-0">
        <div v-if="loading && !data" class="flex items-center gap-2 p-6 text-sm text-muted-foreground">
          <Loader2 class="h-4 w-4 animate-spin" />
          正在读取…
        </div>

        <div
          v-else-if="!data?.entries.length"
          class="flex flex-col items-center gap-2 p-8 text-center text-sm text-muted-foreground"
        >
          <Users class="h-5 w-5" />
          {{ hasFilters ? '没有符合条件的成员' : '还没有成员' }}
        </div>

        <div v-else class="divide-y divide-border/40">
          <a
            v-for="entry in data.entries"
            :key="entry.user_id"
            :href="`/member?id=${entry.user_id}`"
            class="row-action flex flex-wrap items-center gap-x-3 gap-y-1.5 px-4 py-3 transition-colors hover:bg-muted/30"
          >
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-baseline gap-x-2">
                <span class="truncate text-sm font-medium">
                  <MemberName :name="entry.display_name" :signature="entry.signature" />
                </span>
                <span
                  v-if="formatEnrollYear(entry.enroll_year)"
                  class="shrink-0 text-[11px] text-muted-foreground"
                >
                  {{ formatEnrollYear(entry.enroll_year) }}
                </span>
                <span
                  v-if="entry.class_label"
                  class="truncate text-[11px] text-muted-foreground/70"
                >
                  {{ entry.class_label }}
                </span>
              </div>
              <div class="mt-0.5 flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-muted-foreground">
                <span>累计 <span class="font-mono text-foreground">{{ entry.total }}</span></span>
                <span>7 天 <span class="font-mono text-foreground">{{ entry.week }}</span></span>
                <span>30 天 <span class="font-mono text-foreground">{{ entry.month }}</span></span>
                <span>活跃 <span class="font-mono text-foreground">{{ entry.active_days }}</span> 天</span>
                <span v-if="entry.last_active">最近 {{ entry.last_active }}</span>
                <span v-else>还没有练习记录</span>
              </div>
            </div>

            <div class="flex shrink-0 items-center gap-2">
              <span
                v-if="entry.checkin_days > 0"
                class="rounded border border-border/50 px-1.5 py-0.5 text-[11px] text-muted-foreground"
              >
                签到 {{ entry.checkin_days }} 天
              </span>
              <span
                v-for="item in entry.ratings"
                :key="item.platform"
                class="rounded border border-border/50 px-1.5 py-0.5 font-mono text-[11px]"
                :style="ratingStyle(item.platform, item.rating ?? item.max_rating)"
              >
                {{ PLATFORM_SHORT_LABEL[item.platform] }} {{ item.rating ?? item.max_rating }}
              </span>
            </div>
          </a>
        </div>
      </CardContent>
    </Card>

    <p v-if="data?.entries.length" class="text-xs text-muted-foreground/70">
      共 {{ data.entries.length }} 人 · 练习数据由后台定时同步，不是实时值
    </p>
  </div>
</template>
