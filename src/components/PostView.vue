<script setup lang="ts">
/**
 * 文章详情。
 *
 * slug 从路径 ``/post/{slug}`` 或兜底 ``?s=`` 取得，展示预计阅读时长并提供一键复制分享链接。
 */
import MemberName from './MemberName.vue'
import { computed, onMounted, ref } from 'vue'
import { Button } from './ui/button'
import { ApiError, formatAttachmentSize, postApi, postAttachmentUrl, type PostDetail } from '../lib/api'
import { useAuth } from '../lib/auth'
import { renderMarkdown } from '../lib/markdown'

const post = ref<PostDetail | null>(null)
const loading = ref(true)
const error = ref('')
const copiedLink = ref(false)
const { user, ready, isCampusMember, ensureLoaded } = useAuth()
const showCampusHint = computed(() => post.value?.campus_attachments && ready.value && !isCampusMember.value)
const loginLink = computed(() => `/login?next=${encodeURIComponent(`/post/${encodeURIComponent(slug.value)}#attachments`)}`)

const slug = computed(() => {
  const m = window.location.pathname.match(/^\/(?:post|blog)\/(.+?)\/?$/)
  if (m) return decodeURIComponent(m[1])
  return new URLSearchParams(window.location.search).get('s') ?? ''
})

const html = computed(() => (post.value ? renderMarkdown(post.value.body) : ''))

const readingMinutes = computed(() => {
  const raw = post.value?.body ?? ''
  const plain = raw.replace(/```[\s\S]*?```/g, ' ').replace(/[#>*_`[\]()-]/g, ' ')
  const cjk = (plain.match(/[\u4e00-\u9fff]/g) ?? []).length
  const words = (plain.replace(/[\u4e00-\u9fff]/g, ' ').match(/[A-Za-z0-9_]+/g) ?? []).length
  return Math.max(1, Math.ceil((cjk + words * 1.5) / 360))
})

function fmtDate(iso: string): string {
  const d = new Date(iso)
  return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日`
}

async function copyShareLink() {
  try {
    await navigator.clipboard.writeText(window.location.href)
    copiedLink.value = true
    window.setTimeout(() => {
      copiedLink.value = false
    }, 2000)
  } catch {
    /* 剪贴板权限受限时忽略 */
  }
}

onMounted(async () => {
  if (!slug.value) {
    error.value = '缺少文章地址'
    loading.value = false
    return
  }
  try {
    post.value = await postApi.detail(slug.value)
    if (post.value.campus_attachments) void ensureLoaded()
    document.title = `${post.value.title} - 算法竞赛工作坊`
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '加载失败，请稍后重试'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="mx-auto w-full max-w-3xl">
    <p v-if="loading" class="py-10 text-sm text-muted-foreground">正在读取…</p>

    <div v-else-if="error" class="py-10">
      <p class="text-sm text-destructive">{{ error }}</p>
      <a href="/blog" class="mt-3 inline-block text-sm text-muted-foreground hover:text-foreground">← 回博客列表</a>
    </div>

    <article v-else-if="post">
      <div class="mb-4 flex items-center justify-between gap-2">
        <a href="/blog" class="text-xs text-muted-foreground hover:text-foreground">← 博客</a>
        <Button size="sm" variant="ghost" @click="copyShareLink">
          {{ copiedLink ? '已复制链接' : '复制链接' }}
        </Button>
      </div>

      <h1 class="page-title">
        <span v-if="post.is_popup" class="mr-1.5 align-middle text-sm font-normal text-muted-foreground">公告</span>
        {{ post.title }}
      </h1>
      <p class="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
        <span>{{ fmtDate(post.published_at) }}</span>
        <template v-if="post.author_name"><span>· <MemberName :name="post.author_name" :signature="post.author_signature" /></span></template>
        <span>· 约 {{ readingMinutes }} 分钟阅读</span>
      </p>

      <!-- eslint-disable-next-line vue/no-v-html -->
      <div class="prose mt-6 max-w-none dark:prose-invert" v-html="html" />

      <section v-if="post.attachments?.length || showCampusHint" id="attachments"
        aria-labelledby="post-files-title" class="mt-8 min-w-0 scroll-mt-20 border-t border-border/60 pt-5">
        <h2 id="post-files-title" class="mb-3 text-base font-semibold">附件</h2>
        <div v-if="post.attachments?.length" class="surface-card list-divided overflow-hidden">
          <div v-for="file in post.attachments" :key="file.id"
            class="flex min-w-0 flex-wrap items-center justify-between gap-x-3 gap-y-1 px-4 py-2.5">
            <div class="min-w-0 flex-auto">
              <p class="break-all text-sm font-medium">{{ file.filename }}</p>
              <p class="text-xs tabular-nums text-muted-foreground">
                {{ formatAttachmentSize(file.size) }}<template v-if="file.visibility === 'campus'"> · 仅校内成员</template>
              </p>
            </div>
            <div class="flex shrink-0 gap-3 text-sm">
              <a v-if="file.previewable" :href="postAttachmentUrl(post.slug, file.id, true)"
                target="_blank" rel="noopener" :aria-label="`预览 ${file.filename}`"
                class="inline-flex min-h-11 items-center text-muted-foreground hover:text-foreground">预览</a>
              <a :href="postAttachmentUrl(post.slug, file.id)" data-astro-reload
                :aria-label="`下载 ${file.filename}`"
                class="inline-flex min-h-11 items-center font-medium text-primary hover:underline">下载</a>
            </div>
          </div>
        </div>
        <p v-if="showCampusHint" class="mt-3 text-sm text-muted-foreground">
          此公告含仅校内成员可下载的附件。
          <a v-if="!user" :href="loginLink" class="text-primary underline underline-offset-4">登录查看</a>
        </p>
      </section>
    </article>
  </div>
</template>
