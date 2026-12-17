<script setup lang="ts">
/**
 * 博客列表。
 *
 * 文章存在后端数据库，列表按 sort_order 排——公告置顶靠大 sort_order。
 * 提供 RSS 订阅链接和站内关键词筛选。
 */
import MemberName from './MemberName.vue'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import ListResults from './ui/ListResults.vue'
import { Input } from './ui/input'
import { ApiError, postApi, type PostSummary } from '../lib/api'
import { useAuth } from '../lib/auth'

const { ensureLoaded } = useAuth()

const posts = ref<PostSummary[]>([])
const loading = ref(true)
const error = ref('')
const query = ref('')

const filteredPosts = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return posts.value
  return posts.value.filter(
    (p) =>
      p.title.toLowerCase().includes(q) ||
      p.excerpt.toLowerCase().includes(q) ||
      (p.author_name ?? '').toLowerCase().includes(q),
  )
})


function fmtDate(iso: string): string {
  const d = new Date(iso)
  return `${d.getFullYear()}/${String(d.getMonth() + 1).padStart(2, '0')}/${String(d.getDate()).padStart(2, '0')}`
}

let request = 0
onUnmounted(() => { request++ })

async function load() {
  const id = ++request
  loading.value = true
  error.value = ''
  try {
    const result = await postApi.list()
    if (id === request) posts.value = result
  } catch (err) {
    if (id !== request) return
    error.value = err instanceof ApiError ? err.message : '加载失败，请稍后重试'
  } finally {
    if (id === request) loading.value = false
  }
}

onMounted(() => {
  void Promise.all([ensureLoaded(), load()])
})
</script>

<template>
  <div class="page-shell">
    <div class="page-header">
      <div>
        <h1 class="page-title">博客</h1>
        <p class="page-subtitle">学习笔记、算法总结与站点公告</p>
      </div>
      <div class="flex w-full items-center gap-2 sm:w-auto">
        <Input
          type="search"
          v-model="query"
          aria-label="搜索文章"
          placeholder="搜索标题、摘要或作者"
          class="w-full sm:w-56"
        />
        <a
          href="/blog/rss.xml"
          target="_blank"
          rel="noopener noreferrer"
          class="shrink-0 text-xs text-muted-foreground hover:text-foreground"
          title="RSS 订阅"
        >
          RSS
        </a>
      </div>
    </div>

    <ListResults
      :loading="loading"
      :error="error"
      :total="posts.length"
      :count="filteredPosts.length"
      noun="文章"
      @retry="load"
      @reset="query = ''"
    >
      <a
        v-for="post in filteredPosts"
        :key="post.id"
        :href="`/post/${encodeURIComponent(post.slug)}`"
        class="row-action block px-4 py-4"
      >
        <h2 class="text-base font-medium tracking-tight">
          <span v-if="post.is_popup" class="mr-1.5 text-xs font-normal text-muted-foreground">公告</span>
          {{ post.title }}
        </h2>
        <p v-if="post.excerpt" class="mt-1 line-clamp-2 text-sm leading-relaxed text-muted-foreground">
          {{ post.excerpt }}
        </p>
        <p class="mt-2 text-xs text-muted-foreground">
          {{ fmtDate(post.published_at) }}
          <template v-if="post.author_name"> · <MemberName :name="post.author_name" :signature="post.author_signature" /></template>
        </p>
      </a>
    </ListResults>
  </div>
</template>
