<script setup lang="ts">
import MemberName from './MemberName.vue'
import { onMounted, ref } from 'vue'
import { ApiError, authApi, oauthApi, type OAuthAuthorizeInfo, type OAuthAuthorizeParams } from '../lib/api'
import { getPasskey, passkeySupported } from '../lib/webauthn'
import { Button } from './ui/button'
import ActionNotice from './ui/ActionNotice.vue'

const loading = ref(true)
const submitting = ref(false)
const switchingPasskey = ref(false)
const canPasskey = ref(false)
const error = ref('')
const info = ref<OAuthAuthorizeInfo | null>(null)
const params = ref<OAuthAuthorizeParams | null>(null)

function readParamsFromLocation(): OAuthAuthorizeParams | null {
  const qs = new URLSearchParams(window.location.search)
  const client_id = qs.get('client_id')?.trim() ?? ''
  const redirect_uri = qs.get('redirect_uri')?.trim() ?? ''
  if (!client_id || !redirect_uri) return null
  return {
    client_id,
    redirect_uri,
    response_type: qs.get('response_type')?.trim() || 'code',
    scope: qs.get('scope')?.trim() || undefined,
    state: qs.get('state')?.trim() || undefined,
    code_challenge: qs.get('code_challenge')?.trim() || undefined,
    code_challenge_method: qs.get('code_challenge_method')?.trim() || undefined,
  }
}

onMounted(async () => {
  canPasskey.value = passkeySupported()
  const parsed = readParamsFromLocation()
  if (!parsed) {
    error.value = '授权链接缺少必要参数（client_id 或 redirect_uri）'
    loading.value = false
    return
  }
  params.value = parsed
  try {
    const res = await oauthApi.authorizeInfo(parsed)
    if (!res.authenticated) {
      const next = `${window.location.pathname}${window.location.search}`
      const loginQuery = new URLSearchParams({ next })
      const loginMethod = new URLSearchParams(window.location.search).get('login_method')
      if (loginMethod === 'qr' || loginMethod === 'passkey') {
        loginQuery.set('method', loginMethod)
      }
      window.location.replace(`/login?${loginQuery.toString()}`)
      return
    }
    info.value = res
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '无法加载授权信息，请检查链接是否有效'
  } finally {
    loading.value = false
  }
})

async function switchAccountWithPasskey() {
  if (!params.value || !canPasskey.value || switchingPasskey.value || submitting.value) return
  switchingPasskey.value = true
  error.value = ''
  try {
    const { options } = await authApi.passkeyLoginBegin()
    const credential = await getPasskey(options)
    await authApi.passkeyLoginComplete(String((options as Record<string, unknown>).challenge), credential)
    info.value = await oauthApi.authorizeInfo(params.value)
  } catch (err) {
    const name = err instanceof Error ? err.name : ''
    if (name !== 'NotAllowedError' && name !== 'AbortError') {
      error.value = err instanceof ApiError ? err.message : (err as Error).message || '通行密钥切换账号失败'
    }
  } finally {
    switchingPasskey.value = false
  }
}

async function decide(approve: boolean) {
  if (!params.value || submitting.value) return
  submitting.value = true
  error.value = ''
  try {
    const res = await oauthApi.authorize({ ...params.value, approve })
    window.location.assign(res.redirect_url)
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '授权处理失败，请稍后重试'
    submitting.value = false
  }
}
</script>

<template>
  <p v-if="loading" class="py-12 text-sm text-muted-foreground">正在检查工作坊登录状态与授权请求…</p>

  <div v-else-if="error && !info" class="surface-card space-y-3 p-5">
    <h1 class="text-base font-semibold text-destructive">授权请求无效</h1>
    <p class="text-sm text-muted-foreground">{{ error }}</p>
    <a href="/" class="text-sm text-primary hover:underline">返回工作坊首页</a>
  </div>

  <div v-else-if="info" class="surface-card space-y-5 p-5">
    <header class="space-y-1">
      <p class="text-xs text-muted-foreground">工作坊 OAuth 一键认证</p>
      <h1 class="text-lg font-semibold tracking-tight">{{ info.client.name }}</h1>
      <p v-if="info.client.description" class="text-sm text-muted-foreground">{{ info.client.description }}</p>
    </header>

    <div class="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border/60 px-3 py-2.5 text-sm">
      <div>
        <p class="text-xs text-muted-foreground">当前登录账号</p>
        <p class="mt-0.5 flex flex-wrap items-center gap-2 font-medium">
          <span><MemberName :name="info.user_display_name" :signature="info.user_signature" /></span>
          <span class="font-mono text-xs text-muted-foreground">{{ info.user_student_id }}</span>
        </p>
      </div>
      <Button
        v-if="canPasskey"
        type="button"
        variant="outline"
        size="sm"
        :disabled="switchingPasskey || submitting"
        @click="switchAccountWithPasskey"
      >
        {{ switchingPasskey ? '验证中…' : '通行密钥切换' }}
      </Button>
    </div>

    <div class="space-y-2">
      <p class="text-xs text-muted-foreground">该应用申请获取以下信息：</p>
      <div class="list-divided">
        <div v-for="scope in info.scopes" :key="scope.key" class="py-2">
          <p class="text-sm font-medium">{{ scope.label }}</p>
          <p class="text-xs text-muted-foreground">{{ scope.description }}</p>
        </div>
      </div>
    </div>

    <ActionNotice
      v-if="!info.eligible"
      :message="info.ineligible_reason || '当前账号不符合该应用的授权条件'"
      variant="error"
    />

    <ActionNotice :message="error" variant="error" />

    <div class="flex flex-wrap items-center gap-2 pt-1">
      <Button v-if="info.eligible" class="flex-1" :disabled="submitting" @click="decide(true)">
        {{ submitting ? '处理中…' : '同意并一键认证' }}
      </Button>
      <Button variant="outline" :class="info.eligible ? '' : 'flex-1'" :disabled="submitting" @click="decide(false)">拒绝</Button>
    </div>

    <p class="text-xs leading-relaxed text-muted-foreground">
      授权后将跳转回 <span class="break-all font-mono">{{ info.redirect_uri }}</span>。工作坊仅校验本次身份，不会泄露你的密码。
    </p>
  </div>
</template>
