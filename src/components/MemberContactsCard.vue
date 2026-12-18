<script setup lang="ts">
import CopyValue from './ui/CopyValue.vue'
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
      <div v-if="qqUrl" class="flex flex-wrap items-center gap-x-3 gap-y-1.5 px-4 py-2.5">
        <div class="min-w-0">
          <span class="text-sm">QQ</span>
        </div>
        <CopyValue v-if="contacts.qq" label="复制 QQ 号" :text="contacts.qq" />
        <div class="ml-auto flex items-center">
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
      <div v-if="contacts.wechat" class="flex flex-wrap items-center gap-x-3 gap-y-1.5 px-4 py-2.5">
        <div class="min-w-0">
          <span class="text-sm">微信</span>
        </div>
        <CopyValue label="复制微信号" :text="contacts.wechat" />
      </div>
      <div v-if="contacts.email" class="flex flex-wrap items-center gap-x-3 gap-y-1.5 px-4 py-2.5">
        <div class="min-w-0">
          <span class="text-sm">邮箱</span>
        </div>
        <CopyValue label="复制邮箱" :text="contacts.email" />
        <a
          :href="`mailto:${contacts.email}`"
          class="ml-auto inline-flex min-h-11 shrink-0 items-center px-2 text-sm text-primary hover:underline"
        >
          写邮件
        </a>
      </div>
    </div>
  </section>
</template>
