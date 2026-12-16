<script setup lang="ts">
/**
 * 题单总览。
 *
 * 顶层同时列出合集和散装题单，支持按关键词快速筛选。
 * 未登录时不显示进度条：过题进度属于个人数据。
 */
import { computed, onMounted, ref } from 'vue'
import { Input } from './ui/input'
import { ApiError, problemListApi, type ProblemListSummary } from '../lib/api'
import { useAuth } from '../lib/auth'
import ActionNotice from './ui/ActionNotice.vue'

const { user, ensureLoaded } = useAuth()

const lists = ref<ProblemListSummary[]>([])
const loading = ref(true)
const error = ref('')
const query = ref('')

const showProgress = computed(() => !!user.value)

const filteredLists = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return lists.value
  return lists.value.filter(
    (item) =>
      item.title.toLowerCase().includes(q) ||
      item.description.toLowerCase().includes(q),
  )
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    lists.value = await problemListApi.list()
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '加载失败，请稍后重试'
  } finally {
    loading.value = false
  }
}

function percent(done: number, total: number): number {
  if (total <= 0) return 0
  return Math.round((done / total) * 100)
}

function go(path: string) {
  import('astro:transitions/client').then(({ navigate }) => navigate(path))
}

onMounted(() => {
  void Promise.all([ensureLoaded(), load()])
})
</script>

<template>
  <div class="space-y-4">
    <div class="page-header">
      <div>
        <h1 class="page-title">题单</h1>
        <p class="page-subtitle">按算法专题整理的训练题单与合集</p>
      </div>
      <Input
        v-if="!loading && lists.length > 3"
        v-model="query"
        aria-label="筛选题单"
        placeholder="搜索题单标题或说明"
        class="w-full sm:w-64"
      />
    </div>

    <ActionNotice :message="error" variant="error" />

    <p v-if="loading" class="py-6 text-sm text-muted-foreground">正在读取…</p>

    <p v-else-if="!lists.length" class="py-8 text-sm text-muted-foreground">还没有题单</p>

    <p v-else-if="!filteredLists.length" class="py-8 text-sm text-muted-foreground">没有匹配的题单</p>

    <div v-else class="surface-card list-divided overflow-hidden">
      <button
        v-for="item in filteredLists"
        :key="item.id"
        type="button"
        class="row-action w-full px-4 py-3 text-left"
        @click="go(`/problems/view?id=${item.id}`)"
      >
        <div class="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
          <span class="text-sm font-medium">{{ item.title }}</span>
          <span class="text-xs text-muted-foreground">
            <template v-if="item.kind === 'collection'">{{ item.item_count }} 个题单 · {{ item.total_problems }} 题</template>
            <template v-else>{{ item.total_problems }} 题</template>
          </span>
          <span
            v-if="showProgress && item.total_problems > 0 && item.done_count >= item.total_problems"
            class="text-xs font-medium text-emerald-700 dark:text-emerald-400"
          >
            已完成
          </span>
        </div>
        <p v-if="item.description" class="mt-0.5 text-xs text-muted-foreground">{{ item.description }}</p>

        <div v-if="showProgress && item.total_problems > 0" class="mt-2 flex max-w-md items-center gap-2">
          <div class="h-1 flex-1 overflow-hidden rounded-full bg-muted">
            <div
              class="h-full rounded-full bg-primary"
              :style="{ width: `${percent(item.done_count, item.total_problems)}%` }"
            />
          </div>
          <span class="shrink-0 font-mono text-xs text-muted-foreground">{{ item.done_count }}/{{ item.total_problems }}</span>
        </div>
      </button>
    </div>
  </div>
</template>
