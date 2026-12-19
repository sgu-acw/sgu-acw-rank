<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { Button } from './ui/button'
import RefreshButton from './ui/RefreshButton.vue'
import ActionNotice from './ui/ActionNotice.vue'
import AccessGate from './AccessGate.vue'
import CampLeaderboard from './CampLeaderboard.vue'
import CampResultNotice from './CampResultNotice.vue'
import { ApiError, campApi, PLATFORM_META, platformLabel, type CampDetail } from '../lib/api'
import { useAuth } from '../lib/auth'
import { confirmAction } from '../lib/confirm'
const { user, isCampusMember, ready, ensureLoaded } = useAuth()
const camp = ref<CampDetail | null>(null)
const loading = ref(true)
const refreshing = ref(false)
const error = ref('')
const busy = ref(false)
const notice = ref('')
const now = ref(Date.now())
const id = ref(0)
let timer: ReturnType<typeof setInterval> | undefined
let disposed = false
let lastFetch = 0
let lastBoundary = ''
const countdown = computed(() => {
  if (!camp.value || camp.value.started) return ''
  const minutes = Math.max(0, Math.ceil((Date.parse(camp.value.start_at) - now.value) / 60000))
  return minutes >= 1440 ? `${Math.floor(minutes / 1440)} 天后开始` : minutes >= 60 ? `${Math.floor(minutes / 60)} 小时后开始` : minutes ? `${minutes} 分钟后开始` : '正在开放题目…'
})
const elapsedPercent = computed(() => {
  if (!camp.value || !camp.value.started || camp.value.ended) return null
  const start = Date.parse(camp.value.start_at)
  const end = Date.parse(camp.value.end_at)
  if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) return null
  return Math.max(0, Math.min(100, Math.round(((now.value - start) / (end - start)) * 100)))
})
const canCancel = computed(() => camp.value?.can_unregister && now.value < Date.parse(camp.value.start_at))
const canRegister = computed(() => camp.value?.can_register && now.value < Date.parse(camp.value.end_at))
function fmt(iso: string) { return new Date(iso).toLocaleString('zh-CN', { month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false }) }
async function load() {
  if (refreshing.value || !id.value) return
  refreshing.value = true
  try {
    const data = await campApi.detail(id.value)
    if (!disposed) { camp.value = data; error.value = ''; lastFetch = Date.now() }
  } catch (err) { if (!disposed) error.value = err instanceof ApiError ? err.message : '读取失败，请稍后重试' }
  finally { refreshing.value = false; loading.value = false }
}
async function register() {
  if (!camp.value || busy.value || !canRegister.value) return
  busy.value = true; error.value = ''
  try { await campApi.register(camp.value.id); notice.value = '报名成功'; await load() }
  catch (err) { error.value = err instanceof ApiError ? err.message : '报名失败，请重试' }
  finally { busy.value = false }
}
async function unregister() {
  if (!camp.value || busy.value || !canCancel.value || !await confirmAction('取消这次集训的报名？开始前可以重新报名。', '取消报名')) return
  busy.value = true; error.value = ''
  try { await campApi.unregister(camp.value.id); notice.value = '已取消报名'; await load() }
  catch (err) { error.value = err instanceof ApiError ? err.message : '取消失败，请重试' }
  finally { busy.value = false }
}
function tick() {
  now.value = Date.now()
  if (document.hidden || busy.value || !camp.value) return
  const boundary = now.value >= Date.parse(camp.value.end_at) ? 'ended' : now.value >= Date.parse(camp.value.start_at) ? 'started' : 'scheduled'
  if (boundary !== lastBoundary || (camp.value.phase !== 'finalized' && now.value - lastFetch >= 60000)) {
    lastBoundary = boundary; lastFetch = now.value; void load()
  }
}
onMounted(async () => {
  await ensureLoaded()
  if (disposed) return
  if (!isCampusMember.value) { loading.value = false; return }
  const raw = Number(new URLSearchParams(location.search).get('id'))
  if (!Number.isSafeInteger(raw) || raw <= 0) { error.value = '集训地址不完整，请返回列表选择集训。'; loading.value = false; return }
  id.value = raw
  await load()
  if (disposed) return
  tick(); timer = setInterval(tick, 1000)
  document.addEventListener('visibilitychange', tick)
})
onUnmounted(() => { disposed = true; clearInterval(timer); document.removeEventListener('visibilitychange', tick) })
</script>

<template>
  <AccessGate
    v-if="ready && !isCampusMember"
    :mode="user ? 'campus' : 'login'"
    title="集训详情仅对校内成员开放"
  />

  <div v-else class="page-shell">
    <div class="flex flex-wrap items-center gap-2">
      <a href="/camps" class="mr-auto inline-flex min-h-11 items-center text-sm text-muted-foreground hover:text-foreground">← 全部集训</a>
      <RefreshButton v-if="id" :busy="refreshing" :disabled="busy" @click="load" />
    </div>

    <p v-if="error" role="alert" class="rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive">
      {{ error }}
      <button v-if="id" type="button" class="ml-2 underline disabled:opacity-50" :disabled="refreshing" @click="load">重试</button>
    </p>
    <ActionNotice :message="notice" />

    <p v-if="loading" class="py-8 text-sm text-muted-foreground">正在读取集训…</p>

    <template v-else-if="camp">
      <header class="space-y-1.5">
        <h1 class="page-title break-words">{{ camp.name }}</h1>
        <p class="text-sm text-muted-foreground">
          {{ fmt(camp.start_at) }} 开始 · {{ fmt(camp.end_at) }} 截止
          <span v-if="countdown">（{{ countdown }}）</span>
        </p>
        <p class="text-xs text-muted-foreground">{{ camp.registration_count }} 人报名 · {{ camp.problem_count }} 道题 · 时间按本地时区显示</p>
        <div v-if="elapsedPercent !== null" class="flex max-w-md items-center gap-2 pt-1">
          <div class="h-1 flex-1 overflow-hidden rounded-full bg-muted">
            <div class="h-full rounded-full bg-primary" :style="{ width: `${elapsedPercent}%` }" />
          </div>
          <span class="font-mono text-xs text-muted-foreground">进行中 {{ elapsedPercent }}%</span>
        </div>
        <p v-if="camp.description" class="select-text whitespace-pre-wrap break-words pt-1 text-sm leading-relaxed text-muted-foreground">{{ camp.description }}</p>
      </header>

      <CampResultNotice :status="camp" />

      <section v-if="camp.ended && !camp.registered" class="surface-card flex flex-wrap items-center gap-3 px-4 py-3">
        <p class="mr-auto text-sm text-muted-foreground">集训已结束，题单已公开，可以直接查看和练习。</p>
        <a v-if="!user" href="/login" class="inline-flex min-h-11 items-center text-sm text-primary hover:underline">已报名？登录查看成绩</a>
      </section>

      <section v-else-if="!user" class="surface-card flex flex-wrap items-center gap-3 px-4 py-3">
        <p class="mr-auto text-sm text-muted-foreground">登录后可以报名集训。</p>
        <a href="/login" class="inline-flex min-h-11 items-center rounded-md bg-primary px-4 text-sm text-primary-foreground hover:bg-primary/90">登录</a>
      </section>

      <section v-else-if="!camp.registered" class="surface-card space-y-3 px-4 py-4">
        <template v-if="!camp.ended && camp.platforms.length">
          <p class="text-sm">外部平台成绩需绑定并验证对应账号后同步：</p>
          <p class="flex flex-wrap gap-x-3 text-sm text-muted-foreground">
            <span v-for="p in camp.platforms" :key="p">{{ PLATFORM_META[p]?.label || p }}</span>
          </p>
        </template>
        <p v-if="camp.register_reason" class="text-sm text-muted-foreground">{{ camp.register_reason }}</p>
        <div class="flex flex-wrap items-center gap-2">
          <Button v-if="canRegister" :disabled="busy || refreshing" @click="register">{{ busy ? '报名中…' : '报名集训' }}</Button>
          <a v-if="!camp.ended && camp.platforms.length" href="/me" class="inline-flex min-h-11 items-center px-2 text-sm text-primary hover:underline">管理平台账号 →</a>
        </div>
      </section>

      <section v-else-if="!camp.ended" class="surface-card flex flex-wrap items-center gap-3 px-4 py-3">
        <p class="min-w-0 flex-1 text-sm">
          {{ !camp.started ? `已报名，题目将在 ${fmt(camp.start_at)} 开放。` : '已报名，成绩定期自动更新。' }}
        </p>
        <Button v-if="canCancel" variant="outline" :disabled="busy || refreshing" @click="unregister">取消报名</Button>
      </section>

      <section v-if="camp.ended || (camp.registered && camp.started)" class="space-y-2">
        <h2 class="section-title">题目 · {{ camp.problems.length }}</h2>
        <p v-if="!camp.problems.length" class="text-sm text-muted-foreground">管理员尚未添加题目，请稍后刷新。</p>
        <div v-else class="surface-card list-divided overflow-hidden">
          <a
            v-for="p in camp.problems"
            :key="`${p.platform}:${p.key}`"
            :href="p.platform === 'learn' ? `${p.url}&from=camp:${camp.id}` : p.url"
            target="_blank"
            rel="noreferrer"
            class="row-action flex min-w-0 items-center gap-3 px-4 py-3"
          >
            <span
              v-if="camp.registered"
              class="w-4 shrink-0 text-xs"
              :class="p.done ? 'text-emerald-700 dark:text-emerald-400' : 'text-muted-foreground/50'"
              :aria-label="p.done ? '已通过' : '未通过'"
            >
              {{ p.done ? '✓' : '·' }}
            </span>
            <div class="min-w-0 flex-1">
              <p class="break-words text-sm font-medium">{{ p.name || p.key }}</p>
              <p class="mt-0.5 break-all text-xs text-muted-foreground">{{ platformLabel(p.platform) }} · {{ p.key }}</p>
            </div>
            <span class="shrink-0 text-xs text-muted-foreground">做题</span>
          </a>
        </div>
      </section>

      <CampLeaderboard v-if="camp.registered && camp.started" :entries="camp.leaderboard" :problems="camp.problems" />
    </template>
  </div>
</template>
