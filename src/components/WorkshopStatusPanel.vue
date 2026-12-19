<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import AccessGate from './AccessGate.vue'
import RefreshButton from './ui/RefreshButton.vue'
import { workshopApi, type WorkshopOverride } from '../lib/api'
import { useAuth } from '../lib/auth'
import {
  formatAge,
  overrideUntilText,
  stateDescription,
  stateDotClass,
  stateLabel,
  stateTextClass,
  useWorkshopStatus,
} from '../lib/workshopStatus'

const { user, isCampusMember, ready, ensureLoaded } = useAuth()
const mounted = ref(false)
const { data, state, override, refresh } = useWorkshopStatus(isCampusMember)

const busy = ref(false)
const checkedAt = ref<Date | null>(null)

const label = computed(() =>
  state.value === 'special' ? (override.value?.label ?? '特殊状态') : stateLabel(state.value),
)
const description = computed(() => {
  if (state.value === 'special') {
    const note = override.value?.note ?? ''
    const until = overrideUntilText(override.value?.until)
    return [note, until].filter(Boolean).join(' · ')
  }
  return stateDescription(state.value)
})
const age = computed(() => formatAge(data.value?.age))
const devices = computed(() => data.value?.devices ?? [])

const lastSeenText = computed(() => {
  const ts = data.value?.last_seen
  if (!ts) return '—'
  return new Date(ts * 1000).toLocaleString('zh-CN', { hour12: false })
})

function dotClass() {
  if (state.value === 'special') return 'bg-foreground/60'
  return stateDotClass(state.value)
}
function textClass() {
  if (state.value === 'special') return 'text-foreground'
  return stateTextClass(state.value)
}

async function manualRefresh() {
  busy.value = true
  try {
    await refresh()
    checkedAt.value = new Date()
  } finally {
    busy.value = false
  }
}

// 状态时间表：只读，管理入口在 /admin/status。
const schedule = ref<WorkshopOverride[]>([])

function fmtRange(r: WorkshopOverride): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  const hm = (d: Date) => `${pad(d.getHours())}:${pad(d.getMinutes())}`
  const s = r.start_at ? new Date(r.start_at) : null
  const e = r.until ? new Date(r.until) : null
  if (!s && !e) return '立即生效 · 直到手动关闭'
  if (s && e && s.toDateString() === e.toDateString())
    return `${s.getMonth() + 1}/${s.getDate()} ${hm(s)} – ${hm(e)}`
  const sp = s ? `${s.getMonth() + 1}/${s.getDate()} ${hm(s)}` : '现在'
  const ep = e ? `${e.getMonth() + 1}/${e.getDate()} ${hm(e)}` : '手动关闭'
  return `${sp} – ${ep}`
}

function isCurrent(r: WorkshopOverride): boolean {
  const now = Date.now()
  if (r.start_at && new Date(r.start_at).getTime() > now) return false
  if (r.until && new Date(r.until).getTime() <= now) return false
  return true
}

onMounted(async () => {
  mounted.value = true
  await ensureLoaded()
  if (!isCampusMember.value) return
  try {
    schedule.value = await workshopApi.schedule()
  } catch {
    schedule.value = []
  }
})
</script>

<template>
  <p v-if="!mounted || !ready" class="py-12 text-sm text-muted-foreground">正在读取…</p>

  <AccessGate
    v-else-if="!isCampusMember"
    :mode="user ? 'campus' : 'login'"
    title="工作坊开门状态仅对校内成员开放"
  />

  <div v-else class="page-shell-reading">
    <div class="page-header">
      <div>
        <h1 class="page-title">工作坊状态</h1>
        <p class="page-subtitle">实时查看活动室开门情况与近期状态排期</p>
      </div>
      <RefreshButton :busy="busy" @click="manualRefresh" />
    </div>

    <section class="surface-card space-y-4 p-4 sm:p-5">
      <div class="flex items-center gap-3">
        <span class="h-2.5 w-2.5 shrink-0 rounded-full" :class="dotClass()" />
        <div class="min-w-0">
          <p class="text-xl font-semibold tracking-tight" :class="textClass()">{{ label }}</p>
          <p class="mt-1 text-sm text-muted-foreground">{{ description }}</p>
        </div>
      </div>

      <p v-if="state !== 'special'" class="border-t border-border/50 pt-3 text-xs text-muted-foreground">
        最后心跳 <span class="font-mono text-foreground">{{ age }}</span> · {{ lastSeenText }}
      </p>
      <p v-else class="border-t border-border/50 pt-3 text-xs text-muted-foreground">
        特殊状态生效中，心跳检测暂时不显示。
      </p>

      <div v-if="devices.length" class="flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-border/50 pt-3 text-xs">
        <span v-for="device in devices" :key="device.id" class="inline-flex items-center gap-1.5">
          <span class="h-1.5 w-1.5 rounded-full" :class="device.open ? 'bg-emerald-600' : 'bg-muted-foreground/40'" />
          <span class="font-medium">{{ device.id }}</span>
          <span class="text-muted-foreground">{{ formatAge(device.age) }}</span>
        </span>
      </div>
    </section>

    <!-- 状态时间表：只读展示，管理在 /admin/status -->
    <section v-if="schedule.length" class="surface-card p-4 sm:p-5">
      <h2 class="section-title">状态时间表</h2>
      <div class="mt-3 list-divided">
        <div v-for="r in schedule" :key="r.id" class="flex items-start gap-3 py-2.5 first:pt-0 last:pb-0">
          <span class="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full" :class="isCurrent(r) ? 'bg-foreground' : 'bg-muted-foreground/40'" />
          <div class="min-w-0 flex-1">
            <p class="text-sm font-medium">
              {{ r.label }}
              <span v-if="isCurrent(r)" class="ml-1.5 text-xs font-normal text-muted-foreground">生效中</span>
            </p>
            <p class="mt-0.5 text-xs text-muted-foreground">{{ fmtRange(r) }}</p>
            <p v-if="r.note" class="select-text mt-0.5 text-xs text-muted-foreground">{{ r.note }}</p>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
