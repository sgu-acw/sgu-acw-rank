<script setup lang="ts">
import ActionNotice from './ActionNotice.vue'
import { Button } from './button'

defineProps<{ loading: boolean; error: string; total: number; count: number; noun: string }>()
defineEmits<{ retry: []; reset: [] }>()
</script>

<template>
  <div v-if="loading" role="status" class="surface-card list-divided">
    <span class="sr-only">正在读取{{ noun }}</span>
    <div v-for="n in 4" :key="n" class="space-y-2 p-4 motion-safe:animate-pulse" aria-hidden="true">
      <div class="h-4 w-1/4 rounded bg-muted" />
      <div class="h-3 w-1/2 rounded bg-muted" />
    </div>
  </div>
  <div v-else-if="error" class="flex flex-wrap items-center gap-3">
    <ActionNotice :message="error" variant="error" />
    <Button variant="outline" @click="$emit('retry')">重试</Button>
  </div>
  <div v-else-if="!count" class="surface-card flex flex-col items-center gap-3 py-10 text-sm text-muted-foreground">
    <p role="status">{{ total ? '没有匹配的' : '还没有' }}{{ noun }}</p>
    <Button v-if="total" variant="outline" @click="$emit('reset')">清除搜索</Button>
  </div>
  <div v-else class="surface-card list-divided reveal-content overflow-hidden [overflow-wrap:anywhere]">
    <span class="sr-only" role="status">找到 {{ count }} 项</span>
    <slot />
  </div>
</template>
