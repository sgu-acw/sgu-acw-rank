<script setup lang="ts">
/**
 * 题单详情。
 *
 * 合集进去是一堆子题单，题单进去是题目清单。两种形态共用一个页面，
 * 因为它们的头部（标题、描述、完成度）是一样的。
 *
 * 每道题显示题名、难度、标签、是否完成，点击跳转对应平台。
 * 未登录时不显示完成状态——进度是个人数据。
 */
import MemberName from './MemberName.vue'
import { computed, onMounted, ref } from 'vue'
import ProblemRow from './ProblemRow.vue'
import { Button } from './ui/button'
import { Input } from './ui/input'
import {
  ApiError,
  platformLabel,
  problemListApi,
  type ProblemListDetail,
  type ProblemListRank,
} from '../lib/api'
import { useAuth } from '../lib/auth'
import ActionNotice from './ui/ActionNotice.vue'

const { user, isCampusMember, ensureLoaded } = useAuth()

/**
 * 题单 id 从查询参数里取。
 *
 * 本站是纯静态输出，构建时不知道有哪些题单，所以不能用 /problems/3
 * 这种路径——那需要 getStaticPaths 列举所有 id。与成员资料页同样的处理。
 *
 * 必须在 onMounted 里读 window，服务端渲染时没有 location。
 */
const listId = ref(0)

const data = ref<ProblemListDetail | null>(null)
const loading = ref(true)
const error = ref('')
/** 题单不存在（而不是加载失败）。两种情况的界面不一样。 */
const notFound = ref(false)

/** 完成度排行榜。合集不显示——那要先把子题单的题合并，意义不大。 */
const rank = ref<ProblemListRank | null>(null)
const rankLoading = ref(false)
/** 榜单是否展开。默认收起，免得盖住题目列表。 */
const showRank = ref(false)

/** 合集进去是一堆子题单，题单进去是题目清单。 */
const isCollection = computed(() => data.value?.kind === 'collection')

const showProgress = computed(() => !!user.value)

/** 题单内题目筛选：关键词 + 完成状态 + 平台。 */
const filterQuery = ref('')
const filterStatus = ref<'all' | 'todo' | 'done'>('all')
const filterPlatform = ref<string>('all')

const availablePlatforms = computed(() => {
  const seen = new Set<string>()
  for (const p of data.value?.problems ?? []) seen.add(p.platform)
  return [...seen]
})

const filteredProblems = computed(() => {
  const list = data.value?.problems ?? []
  const q = filterQuery.value.trim().toLowerCase()
  return list.filter((p) => {
    if (filterPlatform.value !== 'all' && p.platform !== filterPlatform.value) return false
    if (showProgress.value) {
      if (filterStatus.value === 'done' && !p.done) return false
      if (filterStatus.value === 'todo' && p.done) return false
    }
    if (!q) return true
    return (
      p.key.toLowerCase().includes(q) ||
      p.name.toLowerCase().includes(q) ||
      p.note.toLowerCase().includes(q) ||
      p.tags.some((t) => t.toLowerCase().includes(q))
    )
  })
})

function percent(done: number, total: number): number {
  if (total <= 0) return 0
  return Math.round((done / total) * 100)
}

let loadSeq = 0
async function load() {
  const seq = ++loadSeq
  loading.value = true
  error.value = ''
  try {
    const detail = await problemListApi.get(listId.value)
    if (seq !== loadSeq) return
    data.value = detail
    // 完成度排行仅对校内成员开放，非校内访客跳过该请求避免多余 401/403。
    if (detail.kind === 'list' && isCampusMember.value) {
      rankLoading.value = true
      try {
        const rankRes = await problemListApi.rank(listId.value)
        if (seq === loadSeq) rank.value = rankRes
      } catch {
        if (seq === loadSeq) rank.value = null
      } finally {
        if (seq === loadSeq) rankLoading.value = false
      }
    } else {
      rank.value = null
    }
  } catch (err) {
    if (seq !== loadSeq) return
    // 404 和「网络坏了」是两回事：前者是这个题单没有，后者是等一下就好。
    if (err instanceof ApiError && err.status === 404) {
      notFound.value = true
    } else {
      error.value = err instanceof ApiError ? err.message : '加载失败，请稍后重试'
    }
  } finally {
    if (seq === loadSeq) loading.value = false
  }
}

function go(path: string) {
  import('astro:transitions/client').then(({ navigate }) => navigate(path))
}

/**
 * 返回按钮去哪。
 *
 * 从合集点进来的题单，返回该回到那个合集——直接扔回顶层列表会让人
 * 丢掉刚才的位置，想再看下一个子题单还得重新找一遍。
 */
const backTarget = computed(() => {
  if (data.value?.collection_id) {
    return { href: `/problems/view?id=${data.value.collection_id}`, label: '合集' }
  }
  return { href: '/problems', label: '题单' }
})

onMounted(async () => {
  const raw = new URLSearchParams(window.location.search).get('id')
  const parsed = Number(raw)
  if (!raw || !Number.isFinite(parsed)) {
    notFound.value = true
    loading.value = false
    return
  }
  listId.value = parsed

  await ensureLoaded()
  await load()
})
</script>

<template>
  <div class="space-y-4">
    <button
      type="button"
      class="text-xs text-muted-foreground transition-colors hover:text-foreground"
      @click="go(backTarget.href)"
    >
      ← {{ backTarget.label }}
    </button>

    <ActionNotice :message="error" variant="error" />

    <p v-if="loading" class="py-8 text-sm text-muted-foreground">正在读取…</p>

    <!-- 题单不存在。给一条明确的出路。 -->
    <div v-else-if="notFound" class="surface-card space-y-3 px-4 py-10 text-center">
      <p class="text-sm text-muted-foreground">这个题单不存在</p>
      <Button size="sm" @click="go('/problems')">看看其他题单</Button>
    </div>

    <template v-else-if="data">
      <!-- 头部：标题、描述、完成度 -->
      <div>
        <div class="flex flex-wrap items-baseline gap-x-2 gap-y-1">
          <h1 class="page-title">{{ data.title }}</h1>
          <span class="text-xs text-muted-foreground">
            <template v-if="isCollection">{{ data.item_count }} 个题单 · {{ data.total_problems }} 题</template>
            <template v-else>{{ data.total_problems }} 题</template>
          </span>
        </div>

        <p v-if="data.description" class="select-text mt-1.5 text-sm text-muted-foreground">{{ data.description }}</p>

        <div v-if="showProgress && data.total_problems > 0" class="mt-3 flex max-w-md items-center gap-2">
          <div class="h-1 flex-1 overflow-hidden rounded-full bg-muted">
            <div class="h-full rounded-full bg-primary" :style="{ width: `${percent(data.done_count, data.total_problems)}%` }" />
          </div>
          <span class="shrink-0 font-mono text-xs text-muted-foreground">
            {{ data.done_count }}/{{ data.total_problems }}（{{ percent(data.done_count, data.total_problems) }}%）
          </span>
        </div>
      </div>

      <!-- 合集：子题单 -->
      <template v-if="isCollection">
        <p v-if="!data.children.length" class="py-6 text-sm text-muted-foreground">这个合集里还没有题单</p>
        <div v-else class="surface-card list-divided overflow-hidden">
          <button
            v-for="child in data.children"
            :key="child.id"
            type="button"
            class="row-action w-full px-4 py-3 text-left"
            @click="go(`/problems/view?id=${child.id}`)"
          >
            <div class="flex flex-wrap items-baseline gap-x-2">
              <span class="text-sm font-medium">{{ child.title }}</span>
              <span class="text-xs text-muted-foreground">{{ child.total_problems }} 题</span>
            </div>
            <p v-if="child.description" class="select-text mt-0.5 text-xs text-muted-foreground">{{ child.description }}</p>
            <div v-if="showProgress && child.total_problems > 0" class="mt-2 flex max-w-sm items-center gap-2">
              <div class="h-1 flex-1 overflow-hidden rounded-full bg-muted">
                <div class="h-full rounded-full bg-primary" :style="{ width: `${percent(child.done_count, child.total_problems)}%` }" />
              </div>
              <span class="shrink-0 font-mono text-xs text-muted-foreground">{{ child.done_count }}/{{ child.total_problems }}</span>
            </div>
          </button>
        </div>
      </template>

      <!-- 完成度排行榜。默认收起。 -->
      <section v-if="!isCollection && rank?.entries.length" class="space-y-2">
        <div class="section-header">
          <h2 class="section-title">完成度排行 <span class="font-normal text-muted-foreground">{{ rank.entries.length }} 人</span></h2>
          <button type="button" class="text-xs text-muted-foreground hover:text-foreground" @click="showRank = !showRank">
            {{ showRank ? '收起' : '展开' }}
          </button>
        </div>
        <div v-if="showRank" class="surface-card list-divided overflow-hidden">
          <div v-for="(entry, index) in rank.entries" :key="entry.user_id" class="flex items-center gap-3 px-4 py-2.5">
            <span class="w-6 shrink-0 text-center font-mono text-xs text-muted-foreground">{{ index + 1 }}</span>
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-baseline gap-x-2">
                <a :href="`/member?id=${entry.user_id}`" class="truncate text-sm font-medium underline-offset-4 hover:underline">
                  <MemberName :name="entry.display_name" :signature="entry.signature" />
                </a>
                <span v-if="entry.class_label" class="text-xs text-muted-foreground">{{ entry.class_label }}</span>
              </div>
              <div class="mt-1.5 flex items-center gap-2">
                <div class="h-1 flex-1 overflow-hidden rounded-full bg-muted">
                  <div class="h-full rounded-full bg-primary" :style="{ width: `${entry.percent}%` }" />
                </div>
                <span class="shrink-0 font-mono text-xs text-muted-foreground">{{ entry.done_count }}/{{ entry.total }}</span>
              </div>
            </div>
            <span class="shrink-0 font-mono text-sm font-semibold">{{ entry.percent }}%</span>
          </div>
        </div>
      </section>

      <!-- 题单：题目清单 -->
      <section v-if="!isCollection" class="surface-card overflow-hidden">
        <div
          v-if="data.problems.length > 0"
          class="flex flex-wrap items-center gap-2 border-b border-border/50 px-3 py-2.5 sm:px-4"
        >
          <Input
            v-model="filterQuery"
            aria-label="筛选题目"
            placeholder="搜题号、题名、标签或备注"
            class="min-w-40 flex-1"
          />

          <div v-if="showProgress" class="segment-tabs" role="group" aria-label="按完成状态筛选">
            <button
              v-for="tab in [
                { key: 'all' as const, label: '全部' },
                { key: 'todo' as const, label: '未做' },
                { key: 'done' as const, label: '已做' },
              ]"
              :key="tab.key"
              type="button"
              class="segment-tab"
              :aria-selected="filterStatus === tab.key"
              @click="filterStatus = tab.key"
            >
              {{ tab.label }}
            </button>
          </div>

          <select
            v-if="availablePlatforms.length > 1"
            v-model="filterPlatform"
            aria-label="按平台筛选"
            class="form-select w-auto"
          >
            <option value="all">全部平台</option>
            <option v-for="plat in availablePlatforms" :key="plat" :value="plat">
              {{ platformLabel(plat) }}
            </option>
          </select>
        </div>

        <p v-if="!data.problems.length" class="px-4 py-8 text-center text-sm text-muted-foreground">
          这个题单里还没有题目
        </p>
        <p v-else-if="!filteredProblems.length" class="px-4 py-8 text-center text-sm text-muted-foreground">
          当前筛选条件下没有匹配的题目
        </p>
        <div v-else class="list-divided">
          <ProblemRow
            v-for="problem in filteredProblems"
            :key="problem.id"
            :problem="problem"
            :show-progress="showProgress"
            :from="`list:${data.id}`"
          />
        </div>
      </section>
    </template>
  </div>
</template>
