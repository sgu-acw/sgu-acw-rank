<script setup lang="ts">
import { computed } from 'vue'
import { cn } from '../../lib/utils'

const props = withDefaults(
  defineProps<{
    message?: string
    variant?: 'success' | 'error' | 'info'
  }>(),
  { message: '', variant: 'success' },
)

const tone = computed(() => {
  if (props.variant === 'error') return 'border-destructive/30 bg-destructive/5 text-destructive'
  if (props.variant === 'info') return 'border-border/60 bg-muted/30 text-muted-foreground'
  return 'border-border/60 bg-muted/30 text-foreground'
})
</script>

<template>
  <div
    v-if="props.message"
    :role="props.variant === 'error' ? 'alert' : 'status'"
    :class="cn('action-notice rounded-md border px-3 py-2 text-sm', tone)"
  >
    <span class="min-w-0 whitespace-pre-line break-words">{{ props.message }}</span>
  </div>
</template>
