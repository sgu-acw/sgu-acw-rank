<script setup lang="ts">
import { computed, ref } from 'vue'
import { Button } from './ui/button'
import ActionNotice from './ui/ActionNotice.vue'
import type { MemberContacts } from '../lib/api'

const props = defineProps<{ contacts: MemberContacts }>()
const feedback = ref('')
const copyFailed = ref(false)

const qqUrl = computed(() => {
  const { qq, qq_link: sharedLink } = props.contacts
  if (sharedLink) return sharedLink
  return qq ? `https://wpa.qq.com/msgrd?v=3&uin=${encodeURIComponent(qq)}&site=qq&menu=yes` : ''
})

async function copy(value: string, label: string) {
  try {
    await navigator.clipboard.writeText(value)
    copyFailed.value = false
    feedback.value = label === '微信号' ? '已复制微信号，可在微信「添加朋友」中搜索。' : `已复制${label}`
  } catch {
    copyFailed.value = true
    feedback.value = `复制失败，请选中${label}手动复制。`
  }
}
</script>

<template>
  <section class="space-y-1.5">
    <h2 class="section-title">联系方式</h2>
    <div class="surface-card list-divided overflow-hidden">
      <div v-if="qqUrl" class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 px-4 py-2.5">
        <div class="min-w-0">
          <span class="text-sm">QQ</span>
          <span v-if="contacts.qq" class="ml-2 break-all font-mono text-sm text-muted-foreground">{{ contacts.qq }}</span>
        </div>
        <div class="flex shrink-0 items-center gap-1">
          <Button v-if="contacts.qq" variant="ghost" size="sm" @click="copy(contacts.qq, 'QQ 号')">复制</Button>
          <a
            :href="qqUrl"
            target="_blank"
            rel="noopener noreferrer"
            class="inline-flex min-h-11 items-center px-2 text-sm text-primary hover:underline"
          >
            {{ contacts.qq_link ? '加 QQ 好友' : 'QQ 会话' }}
          </a>
        </div>
      </div>
      <div v-if="contacts.wechat" class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 px-4 py-2.5">
        <div class="min-w-0">
          <span class="text-sm">微信</span>
          <span class="ml-2 break-all font-mono text-sm text-muted-foreground">{{ contacts.wechat }}</span>
        </div>
        <Button variant="ghost" size="sm" class="shrink-0" @click="copy(contacts.wechat, '微信号')">复制</Button>
      </div>
      <div v-if="contacts.email" class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 px-4 py-2.5">
        <div class="min-w-0">
          <span class="text-sm">邮箱</span>
          <span class="ml-2 break-all text-sm text-muted-foreground">{{ contacts.email }}</span>
        </div>
        <a
          :href="`mailto:${contacts.email}`"
          class="inline-flex min-h-11 shrink-0 items-center px-2 text-sm text-primary hover:underline"
        >
          写邮件
        </a>
      </div>
    </div>
    <ActionNotice :message="feedback" :variant="copyFailed ? 'error' : 'success'" />
  </section>
</template>
