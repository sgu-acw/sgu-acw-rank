<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Button } from './ui/button'
import { ApiError, authApi } from '../lib/api'
import { useAuth } from '../lib/auth'
import ActionNotice from './ui/ActionNotice.vue'

const { user, ensureLoaded } = useAuth()
const token = new URLSearchParams(window.location.search).get('token') || ''
const checking = ref(true)
const confirming = ref(false)
const confirmed = ref(false)
const error = ref('')
const approval = ref<Awaited<ReturnType<typeof authApi.qrLoginInfo>> | null>(null)

onMounted(async () => {
  await ensureLoaded()
  if (!token) {
    error.value = '二维码无效，请在电脑上重新生成'
  } else if (!user.value) {
    const next = `/qr-login?token=${encodeURIComponent(token)}`
    window.location.replace(`/login?next=${encodeURIComponent(next)}`)
    return
  } else {
    try {
      approval.value = await authApi.qrLoginInfo(token)
    } catch (err) {
      error.value = err instanceof ApiError ? err.message : '无法读取登录请求，请重新扫码'
    }
  }
  checking.value = false
})

async function confirmLogin() {
  if (!approval.value || confirming.value || confirmed.value) return
  confirming.value = true
  error.value = ''
  try {
    await authApi.qrLoginApprove(token)
    confirmed.value = true
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '确认失败，请回到电脑重新生成二维码'
  } finally {
    confirming.value = false
  }
}
</script>

<template>
  <div class="surface-card mx-auto w-full max-w-md space-y-4 p-5">
    <h1 class="text-lg font-semibold tracking-tight">{{ approval?.application ? '确认应用登录' : '确认电脑登录' }}</h1>

    <p v-if="checking" class="py-4 text-sm text-muted-foreground" role="status">正在确认手机登录状态…</p>

    <div v-else-if="confirmed" class="space-y-1">
      <p class="text-sm font-medium text-emerald-700 dark:text-emerald-400">已确认电脑登录</p>
      <p class="text-sm text-muted-foreground">可以回到电脑继续使用工作坊。</p>
    </div>

    <template v-else-if="user && approval">
      <p class="text-sm">将以 <strong>{{ user.display_name }}</strong> 的账号登录{{ approval.application || '电脑' }}</p>
      <p v-if="approval.scopes?.length" class="text-sm text-muted-foreground">
        应用将读取{{ approval.scopes.join('、') }}。
      </p>
      <ActionNotice :message="error" variant="error" />
      <Button type="button" class="w-full" :disabled="confirming" @click="confirmLogin">
        {{ confirming ? '确认中…' : '确认登录' }}
      </Button>
    </template>

    <ActionNotice v-else-if="error" :message="error" variant="error" />
  </div>
</template>
