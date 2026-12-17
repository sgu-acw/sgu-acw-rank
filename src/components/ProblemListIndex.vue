<script setup lang="ts">
/**
 * 题单总览。
 *
 * 顶层同时列出合集和散装题单，支持按关键词快速筛选。
 * 未登录时不显示进度条：过题进度属于个人数据。
 */
import { computed, onMounted, onUnmounted, ref } from 'vue'
import ListResults from './ui/ListResults.vue'
import { Input } from './ui/input'
import { ApiError, problemListApi, type ProblemListSummary } from '../lib/api'
import { useAuth } from '../lib/auth'
import { ChevronRight, Folder, ListChecks } from 'lucide-vue-next'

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

let request = 0
onUnmounted(() => { request++ })

async function load() {
  const id = ++request
  loading.value = true
  error.value = ''
  try {
    const result = await problemListApi.list()
    if (id === request) lists.value = result
  } catch (err) {
    if (id !== request) return
    error.value = err instanceof ApiError ? err.message : '加载失败，请稍后重试'
  } finally {
    if (id === request) loading.value = false
  }
}

function percent(done: number, total: number): number {
  if (total <= 0) return 0
  return Math.round((done / total) * 100)
}


onMounted(() => {
  void Promise.all([ensureLoaded(), load()])
})
</script>

<template>
  <div class="space-y-5">
    <div class="page-header">
      <div>
        <h1 class="page-title">题单</h1>
        <p class="page-subtitle">按算法专题整理的训练题单与合集</p>
      </div>
      <Input
        type="search"
        v-model="query"
        aria-label="筛选题单"
        placeholder="搜索题单标题或说明"
        class="w-full sm:w-64"
      />
    </div>

    <ListResults
      :loading="loading"
      :error="error"
      :total="lists.length"
      :count="filteredLists.length"
      noun="题单"
      @retry="load"
      @reset="query = ''"
    >
      <a
        v-for="item in filteredLists"
        :key="item.id"
        :href="`/problems/view?id=${item.id}`"
        class="row-action flex min-h-16 items-center gap-3 px-4 py-4"
      >
        <component :is="item.kind === 'collection' ? Folder : ListChecks" class="size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
        <div class="min-w-0 flex-1">
          <h2 class="text-base font-medium">{{ item.title }}</h2>
          <p v-if="item.description" class="mt-1 text-sm text-muted-foreground">{{ item.description }}</p>
          <p v-if="item.kind === 'collection'" class="mt-1 text-xs text-muted-foreground">合集 · {{ item.item_count }} 个题单</p>
        </div>
        <div class="shrink-0 text-right text-sm tabular-nums text-muted-foreground">
          <template v-if="showProgress && item.total_problems > 0">
            <span v-if="item.done_count >= item.total_problems" class="text-emerald-700 dark:text-emerald-400">已完成</span>
            <span v-else>{{ item.done_count }} / {{ item.total_problems }}</span>
            <div class="mt-2 h-1 w-16 overflow-hidden rounded-full bg-muted sm:w-28">
              <div class="training-progress h-full rounded-full bg-[hsl(var(--highlight))]" :style="{ width: `${percent(item.done_count, item.total_problems)}%` }" />
            </div>
          </template>
          <span v-else>{{ item.total_problems }} 题</span>
        </div>
        <ChevronRight class="row-chevron size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
      </a>
    </ListResults>
  </div>
</template>
