<script setup lang="ts">
/**
 * 工作坊开没开门。
 *
 * 这是首页上最有时效性的一条信息——「现在能不能过去」。所以它不按普通卡片
 * 做，而是一个横条：状态用大字号加颜色直接说结论，补充说明退到次要位置。
 *
 * 开门时圆点会呼吸。这是页面上唯一持续动的元素，用来传递「这是活的」；
 * 其余地方都保持静止，免得抢注意力。
 */
import { computed } from 'vue'
import { formatAge, overrideUntilText, stateDescription, useWorkshopStatus } from '../lib/workshopStatus'

const { data, state, override } = useWorkshopStatus()

/** 三种状态的呈现。集中在一处，免得散在模板里到处判断。 */
const LOOK = {
  open: { label: '开门中', dot: 'bg-emerald-600', text: 'text-emerald-700 dark:text-emerald-400' },
  closed: { label: '没开门', dot: 'bg-muted-foreground/40', text: 'text-foreground' },
  error: { label: '状态未知', dot: 'bg-amber-600', text: 'text-amber-700 dark:text-amber-400' },
  special: { label: '', dot: 'bg-foreground/60', text: 'text-foreground' },
  loading: { label: '检测中', dot: 'bg-muted-foreground/30', text: 'text-muted-foreground' },
} as const

const look = computed(() => LOOK[state.value])
const label = computed(() =>
  state.value === 'special' ? (override.value?.label ?? '特殊状态') : look.value.label,
)
const description = computed(() => {
  if (state.value === 'special') {
    const note = override.value?.note ?? ''
    const until = overrideUntilText(override.value?.until)
    return [note, until].filter(Boolean).join(' · ')
  }
  return stateDescription(state.value)
})
const age = computed(() => (state.value === 'special' ? '' : formatAge(data.value?.age)))
</script>

<template>
  <a href="/status" class="surface-card surface-action flex items-center gap-3 px-4 py-3">
    <span class="h-2 w-2 shrink-0 rounded-full" :class="look.dot" />
    <span class="min-w-0 flex-1">
      <span class="text-sm font-medium" :class="look.text">{{ label }}</span>
      <span class="ml-2 text-xs text-muted-foreground">{{ description }}</span>
      <span v-if="age" class="mt-0.5 block text-xs text-muted-foreground/70">{{ age }}</span>
    </span>
    <span class="shrink-0 text-xs text-muted-foreground">详情</span>
  </a>
</template>
