<script setup lang="ts">
import CopyButton from './CopyButton.vue'

defineProps<{ text: string; label: string }>()
</script>

<template>
  <CopyButton :text="text" :label="label" manual>
    {{ text }}
  </CopyButton>
</template>
