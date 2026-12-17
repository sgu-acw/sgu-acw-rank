<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { learningApi } from '../../lib/learning/api'
import { difficulties, type ProblemSummary } from '../../lib/learning/types'
import { useAuth } from '../../lib/auth'
import Input from '../ui/input/Input.vue'
import Button from '../ui/button/Button.vue'
import RefreshButton from '../ui/RefreshButton.vue'
import ActionNotice from '../ui/ActionNotice.vue'
const { user, ensureLoaded } = useAuth()
const mounted = ref(false)
const signedIn = computed(() => mounted.value && Boolean(user.value))
const rows = ref<ProblemSummary[]>([]), solved = ref<Set<number>>(new Set())
const chapter = ref(''), difficulty = ref(''), tag = ref(''), status = ref('all'), keyword = ref('')
const loading = ref(false), error = ref(''), progressError = ref('')
const page = ref(1), lastId = ref<number | null>(null)
const pageSize = 30
const results = ref<HTMLElement>()
async function changePage(delta: number) {
  page.value = Math.max(1, Math.min(pageCount.value, page.value + delta))
  await nextTick()
  results.value?.focus({ preventScroll: true })
  results.value?.scrollIntoView({ block: 'start' })
}
let serial = 0, initialized = false
const chapters = computed(() => [...new Set(rows.value.map(p => p.chapter))])
const tags = computed(() => [...new Set(rows.value.flatMap(p => p.tags))].sort())
const activeFilters = computed(() => [chapter.value, difficulty.value, tag.value, status.value !== 'all' ? status.value : '', keyword.value.trim()].filter(Boolean).length)
const chapterProgress = (name: string) => ({ total: rows.value.filter(p => p.chapter === name).length, solved: rows.value.filter(p => p.chapter === name && solved.value.has(p.id)).length })
const filtered = computed(() => rows.value.filter(p => {
  if (chapter.value && p.chapter !== chapter.value || difficulty.value && p.difficulty !== difficulty.value || tag.value && !p.tags.includes(tag.value)) return false
  if (status.value === 'done' && !solved.value.has(p.id) || status.value === 'todo' && solved.value.has(p.id)) return false
  const q = keyword.value.trim().toLowerCase()
  return !q || `${p.id} ${p.title} ${p.chapter} ${p.tags.join(' ')}`.toLowerCase().includes(q)
}))
const pageCount = computed(() => Math.max(1, Math.ceil(filtered.value.length / pageSize)))
const visible = computed(() => filtered.value.slice((page.value - 1) * pageSize, page.value * pageSize))
const resume = computed(() => rows.value.find(p => p.id === lastId.value))
function resetFilters() { chapter.value = ''; difficulty.value = ''; tag.value = ''; status.value = 'all'; keyword.value = '' }
watch([chapter, difficulty, tag, status, keyword], () => {
  page.value = 1
  if (!initialized) return
  const params = new URLSearchParams()
  for (const [key, value] of [['q', keyword.value], ['chapter', chapter.value], ['difficulty', difficulty.value], ['tag', tag.value], ['status', status.value === 'all' ? '' : status.value]]) if (value) params.set(key!, value!)
  history.replaceState(history.state, '', `${location.pathname}${params.size ? `?${params}` : ''}`)
})
watch(pageCount, count => { page.value = Math.min(count, page.value) })
async function load() {
  if (loading.value) return
  const request = ++serial; loading.value = true; error.value = ''; progressError.value = ''
  try {
    const data = await learningApi.list()
    if (request !== serial) return
    rows.value = data
    await ensureLoaded()
    if (user.value) {
      try { const progress = await learningApi.progress(); if (request === serial) solved.value = new Set(progress.solved_problem_ids) }
      catch { if (request === serial) progressError.value = '完成记录读取失败，可刷新重试。' }
    } else solved.value = new Set()
  } catch (e) { if (request === serial) error.value = e instanceof Error ? e.message : String(e) }
  finally { if (request === serial) loading.value = false }
}
onMounted(() => {
  mounted.value = true
  const p = new URLSearchParams(location.search)
  keyword.value = p.get('q') || ''; chapter.value = p.get('chapter') || ''; difficulty.value = p.get('difficulty') || ''; tag.value = p.get('tag') || ''; status.value = ['todo', 'done'].includes(p.get('status') || '') ? p.get('status')! : 'all'
  try { lastId.value = Number(localStorage.getItem('learning:last-problem')) || null } catch { /* 忽略 */ }
  initialized = true; void load()
})
onUnmounted(() => { serial++ })
</script>
<template>
  <div class="space-y-4">
    <div class="page-header">
      <div>
        <h1 class="page-title">题库</h1>
        <p class="page-subtitle">
          {{ rows.length || (loading ? '—' : 0) }} 道题 · {{ chapters.length || (loading ? '—' : 0) }} 个章节
          <template v-if="signedIn"> · 已通过 {{ solved.size }}</template>
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-3">
        <a href="/learn/runtimes" class="learning-text-link">语言包</a>
        <RefreshButton :busy="loading" @click="load" />
      </div>
    </div>

    <ActionNotice :message="error" variant="error" />
    <ActionNotice :message="progressError" variant="info" />

    <div class="library-layout">
      <aside class="library-chapters" aria-label="按章节浏览">
        <nav class="space-y-0.5">
          <button type="button" class="chapter-link" :aria-pressed="!chapter" @click="chapter = ''">
            <span>全部题目</span><span>{{ rows.length }}</span>
          </button>
          <button
            v-for="name in chapters"
            :key="name"
            type="button"
            class="chapter-link"
            :aria-pressed="chapter === name"
            @click="chapter = name"
          >
            <span class="truncate">{{ name }}</span>
            <span>{{ signedIn ? `${chapterProgress(name).solved} / ` : '' }}{{ chapterProgress(name).total }}</span>
          </button>
        </nav>
        <p v-if="!signedIn" class="mt-4 text-xs leading-6 text-muted-foreground">
          <a href="/login" class="font-medium text-foreground underline underline-offset-4">登录</a>
          或
          <a href="/register?channel=external" class="font-medium text-foreground underline underline-offset-4">校外注册</a>
          后可云端记录完成进度。未登录也可以直接做题。
        </p>
      </aside>

      <section class="min-w-0 space-y-3" aria-label="题目列表">
        <div class="flex flex-wrap items-center gap-2">
          <Input v-model="keyword" type="search" class="min-w-40 basis-full sm:flex-1" aria-label="搜索题目" placeholder="搜索题名、标签或题号" />
          <select v-model="chapter" aria-label="章节" class="form-select min-w-0 flex-1 sm:w-auto sm:flex-none sm:max-w-full lg:hidden">
            <option value="">全部章节</option>
            <option v-for="c in chapters" :key="c" :value="c">{{ c }}</option>
          </select>
          <select v-model="difficulty" aria-label="难度" class="form-select min-w-0 flex-1 sm:w-auto sm:flex-none sm:max-w-full">
            <option value="">全部难度</option>
            <option v-for="d in difficulties" :key="d" :value="d">{{ d }}</option>
          </select>
          <select v-model="tag" aria-label="标签" class="form-select min-w-0 flex-1 sm:w-auto sm:flex-none sm:max-w-full">
            <option value="">全部标签</option>
            <option v-for="t in tags" :key="t" :value="t">{{ t }}</option>
          </select>
          <div v-if="signedIn" class="segment-tabs max-sm:justify-between max-sm:basis-full" role="group" aria-label="完成状态">
            <button v-for="o in [['all', '全部'], ['todo', '未完成'], ['done', '已通过']]" :key="o[0]" type="button" class="segment-tab max-sm:flex-1" :aria-pressed="status === o[0]" @click="status = o[0]!">{{ o[1] }}</button>
          </div>
          <Button v-if="activeFilters && filtered.length" variant="ghost" size="sm" @click="resetFilters">清除筛选</Button>
        </div>

        <a
          v-if="resume && !activeFilters"
          :href="`/learn/problem?id=${resume.id}`"
          class="row-action flex min-h-11 items-center gap-2 rounded-lg border border-border/60 bg-card px-3.5 text-sm"
        >
          <span class="shrink-0 text-muted-foreground">继续上次</span>
          <span class="truncate font-medium">{{ resume.title }}</span>
        </a>

        <div ref="results" tabindex="-1" class="surface-card overflow-hidden">
          <p v-if="loading && !rows.length" class="px-4 py-8 text-sm text-muted-foreground">正在加载题库…</p>
          <div v-else-if="!filtered.length" class="space-y-2 px-4 py-10 text-center">
            <p class="text-sm font-medium">{{ error ? '暂时无法读取题库' : '没有找到符合条件的题目' }}</p>
            <p class="text-xs text-muted-foreground">{{ error ? '请刷新重试。' : '试试其他关键词，或清除部分筛选条件。' }}</p>
            <Button v-if="activeFilters" variant="outline" size="sm" @click="resetFilters">清除筛选</Button>
          </div>
          <div v-else :key="page" class="list-divided reveal-content">
            <a v-for="p in visible" :key="p.id" :href="`/learn/problem?id=${p.id}`" class="row-action library-row">
              <span class="flex w-12 shrink-0 items-center gap-1.5 font-mono text-xs tabular-nums text-muted-foreground">
                <span
                  v-if="signedIn"
                  class="w-3 shrink-0"
                  :class="solved.has(p.id) ? 'text-emerald-700 dark:text-emerald-400' : 'text-muted-foreground/40'"
                  :aria-label="solved.has(p.id) ? '已通过' : '未完成'"
                >{{ solved.has(p.id) ? '✓' : '·' }}</span>
                {{ p.id.toString().padStart(3, '0') }}
              </span>
              <span class="min-w-0 flex-1">
                <span class="block break-words text-sm font-medium">{{ p.title }}</span>
                <span class="mt-0.5 flex flex-wrap gap-x-2 text-xs text-muted-foreground">
                  <span>{{ p.chapter }}</span>
                  <span v-for="t in p.tags.slice(0, 2)" :key="t">· {{ t }}</span>
                </span>
              </span>
              <span class="learning-difficulty" :data-level="p.difficulty">{{ p.difficulty }}</span>
            </a>
          </div>
        </div>

        <div v-if="filtered.length" class="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
          <span>{{ (page - 1) * pageSize + 1 }}–{{ Math.min(page * pageSize, filtered.length) }} / {{ filtered.length }}</span>
          <div class="flex items-center gap-2">
            <Button variant="outline" size="sm" :disabled="page === 1" @click="changePage(-1)">上一页</Button>
            <span class="tabular-nums">{{ page }} / {{ pageCount }}</span>
            <Button variant="outline" size="sm" :disabled="page === pageCount" @click="changePage(1)">下一页</Button>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>
