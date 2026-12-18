<script setup lang="ts">
import { onUnmounted, ref, watch } from 'vue'
import { TooltipArrow, TooltipContent, TooltipPortal, TooltipProvider, TooltipRoot, TooltipTrigger } from 'radix-vue'
import { Check, Copy } from 'lucide-vue-next'
import { Button } from './button'
import IconButton from './IconButton.vue'
import ActionNotice from './ActionNotice.vue'

const props = defineProps<{ text: string | (() => string); label: string; showLabel?: boolean; manual?: boolean }>()
const state = ref<'idle' | 'busy' | 'done' | 'failed'>('idle')
const fallback = ref('')
const tipOpen = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined
let version = 0

function reset() {
  fallback.value = ''
  version++
  clearTimeout(timer)
  state.value = 'idle'
}
watch(() => props.text, () => {
  tipOpen.value = false
  reset()
})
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
    tipOpen.value = true
    timer = setTimeout(() => {
      tipOpen.value = false
      reset()
    }, 1500)
  } catch {
    if (version !== id) return
    if (props.manual) fallback.value = value
    tipOpen.value = false
    state.value = 'failed'
  }
}
</script>

<template>
  <div class="inline-flex min-w-0 max-w-full flex-wrap items-center align-middle">
    <Button v-if="showLabel" variant="ghost" size="sm" class="px-2 text-xs" :disabled="state === 'busy'" @click="copy">
      {{ state === 'done' ? '已复制' : label }}
    </Button>
    <TooltipProvider v-else :delay-duration="160" disable-closing-trigger ignore-non-keyboard-focus>
      <TooltipRoot v-model:open="tipOpen">
        <TooltipTrigger as-child>
          <Button
            v-if="$slots.default"
            variant="ghost"
            class="copy-value h-auto min-h-6 min-w-0 whitespace-normal break-all px-0 py-0 text-left font-mono text-xs font-normal text-muted-foreground [@media(pointer:coarse)]:min-h-11"
            :aria-label="`${label} ${text}`"
            :disabled="state === 'busy'"
            @click="copy"
          >
            <slot />
          </Button>
          <IconButton v-else hide-title :label="label" :disabled="state === 'busy'" @click="copy">
            <Check v-if="state === 'done'" class="size-3.5 text-emerald-700 dark:text-emerald-400" />
            <Copy v-else class="size-3.5" />
          </IconButton>
        </TooltipTrigger>
        <TooltipPortal>
          <TooltipContent
            :side-offset="3"
            :aria-label="state === 'done' ? '已复制' : label"
            :collision-padding="10"
            class="copy-tip z-[150] flex size-7 select-none items-center justify-center rounded-md bg-foreground text-background shadow-sm"
          >
            <Check v-if="state === 'done'" class="size-3.5 shrink-0" />
            <Copy v-else class="size-3.5 shrink-0" />
            <TooltipArrow class="fill-foreground" :width="8" :height="4" />
          </TooltipContent>
        </TooltipPortal>
      </TooltipRoot>
    </TooltipProvider>
    <span class="sr-only" role="status">{{ state === 'done' ? '已复制' : '' }}</span>
    <ActionNotice v-if="state === 'failed'" variant="error" message="复制失败，请选中内容手动复制。" />
    <textarea v-if="fallback" readonly rows="2" class="form-textarea w-full" aria-label="手动复制内容" :value="fallback" @focus="($event.target as HTMLTextAreaElement).select()" />
  </div>
</template>

<style scoped>
.copy-value {
  cursor: copy;
  transition: background-color var(--motion), color var(--motion), box-shadow var(--motion);
}
.copy-value:is(:focus-visible, [data-state="delayed-open"], [data-state="instant-open"]) {
  color: hsl(var(--highlight));
  background: hsl(var(--highlight) / .1);
}
@media (hover: hover) {
  .copy-value:hover {
    color: hsl(var(--highlight));
    background: hsl(var(--highlight) / .1);
    box-shadow: 0 0 0 3px hsl(var(--highlight) / .1);
  }
}
@media (prefers-reduced-motion: no-preference) {
  :global(.copy-tip) {
    transform-origin: var(--radix-tooltip-content-transform-origin);
    animation: copy-in 130ms ease-out;
  }
  @keyframes copy-in {
    from { opacity: 0; transform: scale(.96); }
  }
}
</style>
