<script setup lang="ts">
import { onUnmounted, ref, watch } from 'vue'
import { Check, Copy } from 'lucide-vue-next'
import { Button } from './button'
import IconButton from './IconButton.vue'
import ActionNotice from './ActionNotice.vue'

const props = defineProps<{ text: string | (() => string); label: string; showLabel?: boolean; manual?: boolean }>()
const state = ref<'idle' | 'busy' | 'done' | 'failed'>('idle')
const fallback = ref('')
let timer: ReturnType<typeof setTimeout> | undefined
let version = 0

function reset() {
  fallback.value = ''
  version++
  clearTimeout(timer)
  state.value = 'idle'
}
watch(() => props.text, reset)
onUnmounted(reset)

async function copy() {
  if (state.value === 'busy') return
  reset()
  const id = version
  state.value = 'busy'
  const value = typeof props.text === 'function' ? props.text() : props.text
  try {
    await navigator.clipboard.writeText(value)
    if (version !== id) return
    state.value = 'done'
    timer = setTimeout(reset, 1800)
  } catch {
    if (version !== id) return
    if (props.manual) fallback.value = value
    state.value = 'failed'
  }
}
</script>

<template>
  <div class="inline-flex min-w-0 max-w-full flex-wrap items-center align-middle">
    <Button v-if="showLabel" variant="ghost" size="sm" :disabled="state === 'busy'" @click="copy">
      {{ state === 'done' ? '已复制' : label }}
    </Button>
    <IconButton v-else :label="state === 'done' ? '已复制' : label" :disabled="state === 'busy'" @click="copy">
      <Check v-if="state === 'done'" class="size-4 text-emerald-700 dark:text-emerald-400" />
      <Copy v-else class="size-4" />
    </IconButton>
    <span class="sr-only" role="status">{{ state === 'done' ? '已复制' : '' }}</span>
    <ActionNotice v-if="state === 'failed'" variant="error" message="复制失败，请选中内容手动复制。" />
    <textarea v-if="fallback" readonly rows="2" class="form-textarea w-full" aria-label="手动复制内容" :value="fallback" @focus="($event.target as HTMLTextAreaElement).select()" />
  </div>
</template>
