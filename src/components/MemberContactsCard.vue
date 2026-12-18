<script setup lang="ts">
import CopyButton from './ui/CopyButton.vue'
import { computed } from 'vue'
import type { MemberContacts } from '../lib/api'

const props = defineProps<{ contacts: MemberContacts }>()
const qqUrl = computed(() => {
  const { qq, qq_link: sharedLink } = props.contacts
  if (sharedLink) return sharedLink
  return qq ? `https://wpa.qq.com/msgrd?v=3&uin=${encodeURIComponent(qq)}&site=qq&menu=yes` : ''
})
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
        <div class="flex min-w-0 flex-wrap items-center gap-1">
          <CopyButton v-if="contacts.qq" label="复制 QQ 号" :text="contacts.qq" />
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
        <CopyButton label="复制微信号" :text="contacts.wechat" />
      </div>
      <div v-if="contacts.email" class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 px-4 py-2.5">
        <div class="min-w-0">
          <span class="text-sm">邮箱</span>
          <span class="ml-2 break-all text-sm text-muted-foreground">{{ contacts.email }}</span>
        </div>
        <CopyButton class="ml-auto" label="复制邮箱" :text="contacts.email" />
        <a
          :href="`mailto:${contacts.email}`"
          class="inline-flex min-h-11 shrink-0 items-center px-2 text-sm text-primary hover:underline"
        >
          写邮件
        </a>
      </div>
    </div>
  </section>
</template>
