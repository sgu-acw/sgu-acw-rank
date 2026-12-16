<script setup lang="ts">
/**
 * 博客列表。
 *
 * 文章存在后端数据库，列表按 sort_order 排——公告置顶靠大 sort_order。
 * 提供 RSS 订阅链接和站内关键词筛选。
 */
import MemberName from './MemberName.vue'
import { computed, onMounted, ref } from 'vue'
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

function go(slug: string) {
  import('astro:transitions/client').then(({ navigate }) => navigate(`/post/${encodeURIComponent(slug)}`))
}

function fmtDate(iso: string): string {
  const d = new Date(iso)
  return `${d.getFullYear()}/${String(d.getMonth() + 1).padStart(2, '0')}/${String(d.getDate()).padStart(2, '0')}`
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    posts.value = await postApi.list()
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '加载失败，请稍后重试'
  } finally {
    loading.value = false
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
          v-if="!loading && posts.length > 3"
          v-model="query"
          aria-label="搜索文章"
          placeholder="搜索文章"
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

    <p v-if="loading" class="py-6 text-sm text-muted-foreground">正在读取…</p>

    <p v-else-if="error" class="py-8 text-sm text-destructive">{{ error }}</p>

    <p v-else-if="!posts.length" class="py-12 text-sm text-muted-foreground">还没有文章</p>

    <p v-else-if="!filteredPosts.length" class="py-12 text-sm text-muted-foreground">没有匹配的文章</p>

    <div v-else class="surface-card list-divided overflow-hidden">
      <a
        v-for="post in filteredPosts"
        :key="post.id"
        :href="`/post/${encodeURIComponent(post.slug)}`"
        class="row-action block px-4 py-4"
        @click.prevent="go(post.slug)"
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
    </div>
  </div>
</template>
