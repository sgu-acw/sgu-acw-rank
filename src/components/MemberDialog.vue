<script setup lang="ts">
/**
 * 成员资料弹窗。
 *
 * 练习榜里点名字时弹出来，不必离开当前页——榜单是拿来横向比较的，跳走再
 * 回来会丢掉滚动位置和筛选状态。
 *
 * 内容与 `/member?id=N` 页面共用 MemberProfileBody。榜单里已经有这个人的
 * 那一行数据了，直接传进去，Body 就不用再拉一遍整个榜单。
 */
import { onMounted, onUnmounted } from 'vue'
import { X } from 'lucide-vue-next'
import MemberProfileBody from './MemberProfileBody.vue'
import IconButton from './ui/IconButton.vue'

const props = defineProps<{ userId: number }>()
const emit = defineEmits<{ close: [] }>()

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') emit('close')
}

onMounted(() => {
  document.addEventListener('keydown', onKeydown)
  // 弹窗打开时禁掉背景滚动，否则滑到底会带动后面的榜单。
  document.body.style.overflow = 'hidden'
})

onUnmounted(() => {
  document.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<template>
  <!--
    Teleport 到 body：position:fixed 一旦某个祖先上有 transform / filter /
    backdrop-filter / will-change，就会被锚到那个祖先而不是视口。挂到 body 下就免疫了。
  -->
  <Teleport to="body">
  <div
    class="fixed inset-0 z-50 overflow-y-auto bg-background/70"
    role="dialog"
    aria-modal="true"
    @click.self="emit('close')"
  >
    <div
      class="flex min-h-full w-full items-stretch justify-center sm:items-start sm:p-4 md:p-8"
      @click.self="emit('close')"
    >
      <div
        class="relative w-full bg-background p-4 sm:max-w-2xl sm:rounded-lg sm:border sm:border-border/60 sm:p-5 sm:shadow-lg"
        style="padding-bottom: calc(1rem + env(safe-area-inset-bottom))"
      >
      <IconButton class="absolute right-1 top-1" label="关闭" @click="emit('close')">
        <X class="h-4 w-4" />
      </IconButton>

      <div class="pr-10">
        <MemberProfileBody :user-id="props.userId" />
      </div>

      <div class="mt-4 border-t border-border/60 pt-3 text-right">
        <a
          :href="`/member?id=${props.userId}`"
          class="text-xs text-primary hover:underline"
        >
          打开完整资料页 →
        </a>
      </div>
      </div>
    </div>
  </div>
  </Teleport>
</template>
