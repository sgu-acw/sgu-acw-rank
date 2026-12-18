<script setup lang="ts">
import CopyButton from '../ui/CopyButton.vue'
import { clipText } from '../../lib/learning/workspace'
defineProps<{ text: string; label: string }>()
</script>
<template>
  <div class="min-w-0">
    <div class="flex min-h-11 items-center justify-between gap-2">
      <span class="text-xs font-medium text-muted-foreground">{{ label }}</span>
      <CopyButton v-if="text" :text="text" :label="`复制${label}`" :manual="clipText(text) !== text" />
    </div>
    <pre class="test-data">{{ clipText(text) || '（空）' }}</pre>
  </div>
</template>
