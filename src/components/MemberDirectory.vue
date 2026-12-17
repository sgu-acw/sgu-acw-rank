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
import AccessGate from './AccessGate.vue'
import { Button } from './ui/button'
import { Input } from './ui/input'
import RefreshButton from './ui/RefreshButton.vue'
import { ApiError, practiceApi, type MemberDirectory } from '../lib/api'
import { useAuth } from '../lib/auth'
import { formatEnrollYear } from '../lib/format'
import { PLATFORM_SHORT_LABEL } from '../lib/rating'
import ActionNotice from './ui/ActionNotice.vue'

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
        <p class="page-subtitle">查看校内成员的练习记录与参赛经历</p>
      </div>
      <RefreshButton :busy="loading" @click="load" />
    </div>

    <div class="grid grid-cols-2 gap-2 lg:grid-cols-[minmax(0,1fr)_10rem_10rem_auto]">
      <Input
        v-model="q"
        type="search"
        class="col-span-2 lg:col-span-1"
        placeholder="搜索姓名或学号"
        aria-label="搜索姓名或学号"
        @input="onSearchInput"
        @keyup.enter="load"
      />
      <select v-model="enrollYear" aria-label="年级" class="form-select" @change="load">
        <option :value="null">全部年级</option>
        <option v-for="year in data?.filters.enroll_years ?? []" :key="year" :value="year">{{ year }} 级</option>
      </select>
      <select v-model="college" aria-label="学院" class="form-select" @change="load">
        <option value="">全部学院</option>
        <option v-for="name in data?.filters.colleges ?? []" :key="name" :value="name">{{ name }}</option>
      </select>
      <Button v-if="hasFilters" variant="outline" class="col-span-2 lg:col-span-1" @click="clearFilters">清除筛选</Button>
    </div>

    <ActionNotice :message="error" variant="error" />

    <AccessGate v-if="needsLogin" :mode="user ? 'campus' : 'login'" title="成员名录仅对校内成员开放" />

    <p v-else-if="loading && !data" class="py-6 text-sm text-muted-foreground">正在读取…</p>

    <p v-else-if="error && !data" class="text-sm text-muted-foreground">请刷新重试。</p>
    <p v-else-if="!data?.entries.length" class="py-8 text-sm text-muted-foreground">
      {{ hasFilters ? '没有符合条件的成员' : '还没有成员' }}
    </p>

    <div v-else class="surface-card list-divided overflow-hidden">
      <a
        v-for="entry in data.entries"
        :key="entry.user_id"
        :href="`/member?id=${entry.user_id}`"
        class="row-action flex flex-wrap items-center gap-x-4 gap-y-1.5 px-4 py-3"
      >
        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-baseline gap-x-2">
            <span class="truncate text-sm font-medium">
              <MemberName :name="entry.display_name" :signature="entry.signature" />
            </span>
            <span v-if="formatEnrollYear(entry.enroll_year)" class="shrink-0 text-xs text-muted-foreground">
              {{ formatEnrollYear(entry.enroll_year) }}
            </span>
            <span v-if="entry.class_label" class="truncate text-xs text-muted-foreground">
              {{ entry.class_label }}
            </span>
          </div>
          <div class="mt-0.5 flex flex-wrap gap-x-3 gap-y-0.5 text-xs text-muted-foreground">
            <span>累计 <span class="font-mono text-foreground">{{ entry.total }}</span></span>
            <span>7 天 <span class="font-mono text-foreground">{{ entry.week }}</span></span>
            <span>30 天 <span class="font-mono text-foreground">{{ entry.month }}</span></span>
            <span>活跃 <span class="font-mono text-foreground">{{ entry.active_days }}</span> 天</span>
            <span v-if="entry.last_active">最近 {{ entry.last_active }}</span>
            <span v-else>还没有练习记录</span>
          </div>
        </div>

        <div class="flex shrink-0 flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
          <span v-if="entry.checkin_days > 0">签到 {{ entry.checkin_days }} 天</span>
          <span v-for="item in entry.ratings" :key="item.platform" class="font-mono">
            {{ PLATFORM_SHORT_LABEL[item.platform] }} {{ item.rating ?? item.max_rating }}
          </span>
        </div>
      </a>
    </div>

    <p v-if="data?.entries.length" class="text-xs text-muted-foreground">
      共 {{ data.entries.length }} 人 · 练习数据由后台定时同步，不是实时值
    </p>
  </div>
</template>
