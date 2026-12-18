<script setup lang="ts">
import CopyButton from './CopyButton.vue'

defineProps<{ text: string; label: string; manual?: boolean }>()
</script>

<template>
  <div class="inline-flex min-w-0 max-w-full items-center">
    <span class="min-w-0 break-all font-mono text-xs text-muted-foreground">{{ text }}</span>
    <CopyButton :text="text" :label="label" :manual="manual" />
  </div>
</template>
