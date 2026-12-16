<script setup lang="ts">
/**
 * 集训列表。
 *
 * 所有集训按状态优先排序：进行中 > 未开始 > 已结束，支持按状态标签快速切换。
 */
import { computed, onMounted, ref } from 'vue'
import AccessGate from './AccessGate.vue'
import { ApiError, campApi, type CampSummary } from '../lib/api'
import { useAuth } from '../lib/auth'

const { user, isCampusMember, ready, ensureLoaded } = useAuth()

const camps = ref<CampSummary[]>([])
const loading = ref(true)
const error = ref('')
const statusFilter = ref<'all' | 'ongoing' | 'upcoming' | 'ended'>('all')

const STATUS_TABS = [
  { key: 'all' as const, label: '全部' },
  { key: 'ongoing' as const, label: '进行中' },
  { key: 'upcoming' as const, label: '未开始' },
  { key: 'ended' as const, label: '已结束' },
]

const sorted = computed(() => {
  const bucket = (c: CampSummary) => (c.ended ? 2 : c.started ? 0 : 1)
  return [...camps.value].sort((a, b) => {
    const d = bucket(a) - bucket(b)
    if (d !== 0) return d
    return Date.parse(b.start_at) - Date.parse(a.start_at)
  })
})

const filteredCamps = computed(() => {
  if (statusFilter.value === 'all') return sorted.value
  return sorted.value.filter((c) => {
    if (statusFilter.value === 'ongoing') return c.started && !c.ended
    if (statusFilter.value === 'upcoming') return !c.started && !c.ended
    return c.ended
  })
})

function stateLabel(c: CampSummary): string {
  if (c.ended) return '已结束'
  if (!c.started) return '未开始'
  return '进行中'
}

function stateClass(c: CampSummary): string {
  if (c.ended) return 'text-muted-foreground/60'
  if (!c.started) return 'text-amber-600 dark:text-amber-500'
  return 'text-emerald-600 dark:text-emerald-500'
}

function formatRange(c: CampSummary): string {
  const fmt = (iso: string) => {
    const d = new Date(iso)
    return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  }
  return `${fmt(c.start_at)} — ${fmt(c.end_at)}`
}

function go(path: string) {
  import('astro:transitions/client').then(({ navigate }) => navigate(path))
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    camps.value = await campApi.list()
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '加载失败，请稍后重试'
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await ensureLoaded()
  if (!isCampusMember.value) {
    loading.value = false
    return
  }
  await load()
})
</script>

<template>
  <AccessGate
    v-if="ready && !isCampusMember"
    :mode="user ? 'campus' : 'login'"
    title="集训仅对校内成员开放"
  />

  <div v-else class="page-shell">
    <div class="page-header">
      <div>
        <h1 class="page-title">集训</h1>
        <p class="page-subtitle">校内专题集训、报名状态与实时完成榜</p>
      </div>
      <div
        v-if="!loading && sorted.length > 0"
        class="segment-tabs"
        role="tablist"
        aria-label="按状态筛选集训"
      >
        <button
          v-for="tab in STATUS_TABS"
          :key="tab.key"
          type="button"
          role="tab"
          :aria-selected="statusFilter === tab.key"
          class="segment-tab"
          @click="statusFilter = tab.key"
        >
          {{ tab.label }}
        </button>
      </div>
    </div>

    <p v-if="loading" class="py-6 text-sm text-muted-foreground">正在读取…</p>

    <p v-else-if="error" class="py-8 text-sm text-destructive">{{ error }}</p>

    <p v-else-if="!sorted.length" class="py-12 text-sm text-muted-foreground">还没有集训</p>

    <p v-else-if="!filteredCamps.length" class="py-12 text-sm text-muted-foreground">当前筛选下没有集训</p>

    <div v-else class="surface-card list-divided overflow-hidden">
      <button
        v-for="camp in filteredCamps"
        :key="camp.id"
        type="button"
        class="row-action flex w-full items-center gap-3 px-4 py-3 text-left"
        @click="go(`/camp?id=${camp.id}`)"
      >
        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-baseline gap-x-2">
            <span class="text-sm font-medium">{{ camp.name }}</span>
            <span class="text-xs" :class="stateClass(camp)">{{ stateLabel(camp) }}</span>
          </div>
          <div class="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-muted-foreground">
            <span>{{ formatRange(camp) }}</span>
            <span>{{ camp.registration_count }} 人报名</span>
            <span>{{ camp.problem_count }} 题</span>
          </div>
        </div>
      </button>
    </div>
  </div>
</template>
