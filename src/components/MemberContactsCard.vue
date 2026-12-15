<script setup lang="ts">
import { computed, ref } from 'vue'
import { Copy, ExternalLink, Mail } from 'lucide-vue-next'
import { Button } from './ui/button'
import { Card, CardContent, CardHeader, CardTitle } from './ui/card'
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
  <Card>
    <CardHeader class="pb-3">
      <CardTitle class="text-sm font-medium">联系方式</CardTitle>
    </CardHeader>
    <CardContent class="min-w-0 space-y-3">
      <ul class="divide-y divide-border/50">
        <li v-if="qqUrl" class="flex flex-wrap items-center justify-between gap-x-3 gap-y-2 pb-3 last:pb-0">
          <div class="min-w-0">
            <p class="text-sm font-medium">QQ</p>
            <p v-if="contacts.qq" class="mt-0.5 break-all font-mono text-sm text-muted-foreground">{{ contacts.qq }}</p>
          </div>
          <div class="flex flex-wrap gap-2">
            <Button v-if="contacts.qq" variant="ghost" class="gap-1.5 px-2" @click="copy(contacts.qq, 'QQ 号')">
              <Copy class="h-4 w-4" aria-hidden="true" /> 复制 QQ 号
            </Button>
            <a
              :href="qqUrl" target="_blank" rel="noopener noreferrer"
              class="inline-flex min-h-11 items-center gap-1.5 rounded-md px-2 text-sm font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              {{ contacts.qq_link ? '加 QQ 好友' : 'QQ 会话' }} <ExternalLink class="h-4 w-4" aria-hidden="true" />
            </a>
          </div>
        </li>
        <li v-if="contacts.wechat" class="flex flex-wrap items-center justify-between gap-x-3 gap-y-2 py-3 first:pt-0 last:pb-0">
          <div class="min-w-0">
            <p class="text-sm font-medium">微信</p>
            <p class="mt-0.5 break-all font-mono text-sm text-muted-foreground">{{ contacts.wechat }}</p>
          </div>
          <Button variant="ghost" class="gap-1.5 px-2" @click="copy(contacts.wechat, '微信号')">
            <Copy class="h-4 w-4" aria-hidden="true" /> 复制微信号
          </Button>
        </li>
        <li v-if="contacts.email" class="flex flex-wrap items-center justify-between gap-x-3 gap-y-2 pt-3 first:pt-0">
          <div class="min-w-0">
            <p class="text-sm font-medium">邮箱</p>
            <p class="mt-0.5 break-all text-sm text-muted-foreground">{{ contacts.email }}</p>
          </div>
          <a
            :href="`mailto:${contacts.email}`"
            class="inline-flex min-h-11 items-center gap-1.5 rounded-md px-2 text-sm font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            <Mail class="h-4 w-4" aria-hidden="true" /> 写邮件
          </a>
        </li>
      </ul>
      <ActionNotice :message="feedback" :variant="copyFailed ? 'error' : 'success'" />
    </CardContent>
  </Card>
</template>
