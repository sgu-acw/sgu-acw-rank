<script setup lang="ts">
import CopyValue from './ui/CopyValue.vue'
/**
 * 个人中心。查看个人资料、修改签名和管理账号安全。
 *
 * 页面本身是公开的（静态站无法在服务端拦人），靠 /auth/me 的结果决定显示
 * 什么。未登录时提示去登录，而不是跳转，这样链接可以安全地分享。
 */
import MemberName from './MemberName.vue'
import { computed, defineAsyncComponent, nextTick, onMounted, ref, watch } from 'vue'
import { X } from 'lucide-vue-next'
import { DialogClose, DialogContent, DialogOverlay, DialogPortal, DialogRoot, DialogTitle, DialogTrigger } from 'radix-vue'
import IconButton from './ui/IconButton.vue'
import { Button } from './ui/button'
import { Input } from './ui/input'
import ActionNotice from './ui/ActionNotice.vue'
import ContactSettingsCard from './ContactSettingsCard.vue'
import HonorArchive from './HonorArchive.vue'
import ProfileChangeCard from './ProfileChangeCard.vue'
import PushSettings from './PushSettings.vue'
import SecuritySettings from './SecuritySettings.vue'
import SessionManager from './SessionManager.vue'
import AccountBindings from './AccountBindings.vue'
import PasswordForm from './PasswordForm.vue'
import { ApiError, authApi } from '../lib/api'
import { PROFILE_SIGNATURE_MAX_LENGTH, useAuth } from '../lib/auth'
import { formatEnrollYear } from '../lib/format'

const { user, isExternal, isCampusMember, loading, ready, ensureLoaded, logout, patchUser } = useAuth()
const QrLoginScanner = defineAsyncComponent(() => import('./QrLoginScanner.vue'))

const profileChangeRef = ref<InstanceType<typeof ProfileChangeCard> | null>(null)
const profileChangeEl = ref<HTMLElement | null>(null)

function openProfileChange() {
  profileChangeRef.value?.openForm()
  profileChangeEl.value?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}

const editingSignature = ref(false)
const signatureButton = ref<InstanceType<typeof Button> | null>(null)
const signatureDraft = ref('')
const signatureBusy = ref(false)
const signatureError = ref('')
const signatureNotice = ref('')
const signatureLength = computed(() => Array.from(signatureDraft.value.trim()).length)
const signatureChanged = computed(() => signatureDraft.value.trim() !== (user.value?.signature ?? ''))

watch(() => user.value?.id, () => {
  editingSignature.value = false
  signatureDraft.value = user.value?.signature ?? ''
  signatureError.value = ''
  signatureNotice.value = ''
}, { immediate: true })

async function openSignature() {
  if (!user.value || signatureBusy.value) return
  if (!editingSignature.value) {
    signatureDraft.value = user.value.signature ?? ''
    signatureError.value = ''
    signatureNotice.value = ''
    editingSignature.value = true
  }
  await nextTick()
  document.getElementById('profile-signature')?.focus()
}

async function closeSignature() {
  editingSignature.value = false
  signatureError.value = ''
  await nextTick()
  signatureButton.value?.$el.focus()
}

async function saveSignature() {
  const userId = user.value?.id
  if (userId == null || signatureBusy.value || !signatureChanged.value || signatureLength.value > PROFILE_SIGNATURE_MAX_LENGTH) return
  signatureBusy.value = true
  signatureError.value = ''
  signatureNotice.value = ''
  try {
    const updated = await authApi.updateMe({ signature: signatureDraft.value.trim() })
    if (user.value?.id !== userId) return
    patchUser({ signature: updated.signature })
    signatureDraft.value = updated.signature ?? ''
    signatureNotice.value = '个性签名已保存'
    signatureBusy.value = false
    await closeSignature()
  } catch (err) {
    if (user.value?.id === userId) signatureError.value = err instanceof ApiError ? err.message : '保存失败'
  } finally {
    signatureBusy.value = false
  }
}

onMounted(() => {
  void ensureLoaded()
})

const levelName = computed(() => {
  switch (user.value?.level) {
    case 1:
      return '普通本科'
    case 2:
      return '专科'
    case 3:
      return '专升本/协同育人'
    default:
      return '—'
  }
})

const roleName = computed(() => {
  switch (user.value?.role) {
    case 'root':
      return 'root'
    case 'admin':
      return '管理员'
    case 'external':
      return '校外账号'
    default:
      return '成员'
  }
})

const academicLabel = computed(() => {
  const u = user.value
  if (!u) return '—'
  const parts = [u.college_name, u.major_name, u.class_label].filter(Boolean)
  if (parts.length > 0) return parts.join(' · ')
  return `${u.college_code} / ${u.major_code}`
})

async function handleLogout() {
  await logout()
  window.location.href = '/'
}

// 静态站在构建时就渲染这些模板，那时没有 window，所以跳转必须走函数。
function go(path: string) {
  import('astro:transitions/client').then(({ navigate }) => navigate(path))
}
</script>

<template>
  <div class="space-y-5">
    <div class="page-header">
      <div>
        <h1 class="page-title">个人中心</h1>
      </div>
      <Button v-if="ready && user" variant="outline" size="sm" @click="handleLogout">退出登录</Button>
    </div>

    <p v-if="loading || !ready" class="py-6 text-sm text-muted-foreground">正在读取…</p>

    <div v-else-if="!user" class="surface-card space-y-4 p-4">
      <p class="text-sm text-muted-foreground">
        登录后可保存个人做题记录与管理账号安全；校内成员还可绑定 OJ 账号、参与集训与查看练习榜单。
      </p>
      <div class="flex flex-wrap gap-2">
        <Button class="flex-1" @click="go('/login')">去登录</Button>
        <Button variant="outline" class="flex-1" @click="go('/register?channel=external')">校外注册</Button>
      </div>
    </div>

    <template v-else>
      <section class="space-y-3">
        <div class="flex flex-wrap items-baseline gap-x-2 gap-y-1">
          <h2 class="text-lg font-semibold tracking-tight">
            <MemberName :name="user.display_name" :signature="user.signature" />
          </h2>
          <CopyValue :text="user.student_id" label="复制登录账号" />
          <span class="text-xs text-muted-foreground">{{ roleName }}</span>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <DialogRoot>
            <DialogTrigger as-child>
              <Button type="button" variant="outline" size="sm" class="lg:hidden">扫码登录电脑</Button>
            </DialogTrigger>
            <DialogPortal>
              <DialogOverlay class="fixed inset-0 z-[100] bg-black/50" />
              <DialogContent :aria-describedby="undefined" class="fixed left-1/2 top-1/2 z-[101] max-h-[85dvh] w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-lg border border-border/60 bg-background p-4 shadow-lg">
                <div class="mb-3 flex items-center justify-between gap-3">
                  <DialogTitle class="text-base font-semibold">扫码登录电脑</DialogTitle>
                  <DialogClose as-child>
                    <IconButton label="关闭扫码器"><X class="h-5 w-5" /></IconButton>
                  </DialogClose>
                </div>
                <QrLoginScanner />
              </DialogContent>
            </DialogPortal>
          </DialogRoot>
          <Button variant="ghost" size="sm" class="text-muted-foreground" @click="openProfileChange">申请改名</Button>
          <Button
            v-if="user.signature !== undefined"
            ref="signatureButton"
            variant="ghost"
            size="sm"
            class="text-muted-foreground"
            :aria-expanded="editingSignature"
            :disabled="signatureBusy"
            @click="openSignature"
          >
            改签名
          </Button>
        </div>
        <ActionNotice :message="signatureNotice" />

        <p v-if="isExternal" class="border-y border-border/60 py-3 text-xs leading-relaxed text-muted-foreground">
          当前为校外体验账号（登录用户名：<span class="font-mono text-foreground">{{ user.student_id }}</span>），已开放题库云端记录、云端 IDE、每日一题与公开题单；校内学籍、OJ 榜单与内部活动暂不开放。
        </p>

        <dl v-else class="grid gap-4 border-y border-border/60 py-3 text-sm sm:grid-cols-3">
          <div>
            <dt class="stat-label">入学年份</dt>
            <dd class="mt-1">{{ formatEnrollYear(user.enroll_year) || '—' }}</dd>
          </div>
          <div>
            <dt class="stat-label">培养层次</dt>
            <dd class="mt-1">{{ levelName }}</dd>
          </div>
          <div class="min-w-0">
            <dt class="stat-label">院系 / 班级</dt>
            <dd class="mt-1 truncate" :title="academicLabel">{{ academicLabel }}</dd>
          </div>
        </dl>
      </section>

      <section v-if="editingSignature" class="surface-card p-4">
        <h2 class="section-title">修改个性签名</h2>
        <form class="mt-3 min-w-0 space-y-3" @submit.prevent="saveSignature">
          <label for="profile-signature" class="sr-only">个性签名</label>
          <p id="profile-signature-help" class="text-xs text-muted-foreground">
            最多 {{ PROFILE_SIGNATURE_MAX_LENGTH }} 个字，留空可清除。
          </p>
          <div class="flex items-center gap-2">
            <Input
              id="profile-signature"
              v-model="signatureDraft"
              aria-describedby="profile-signature-help profile-signature-length"
              :aria-invalid="signatureLength > PROFILE_SIGNATURE_MAX_LENGTH"
              :disabled="signatureBusy"
              class="min-w-0 max-w-xs flex-1"
            />
            <span id="profile-signature-length" class="shrink-0 text-xs" :class="signatureLength > PROFILE_SIGNATURE_MAX_LENGTH ? 'text-destructive' : 'text-muted-foreground'">
              {{ signatureLength }} / {{ PROFILE_SIGNATURE_MAX_LENGTH }}
            </span>
          </div>
          <ActionNotice :message="signatureError" variant="error" />
          <div class="flex gap-2">
            <Button type="submit" :disabled="signatureBusy || !signatureChanged || signatureLength > PROFILE_SIGNATURE_MAX_LENGTH">
              {{ signatureBusy ? '保存中…' : '保存签名' }}
            </Button>
            <Button type="button" variant="outline" :disabled="signatureBusy" @click="closeSignature">取消</Button>
          </div>
        </form>
      </section>

      <div ref="profileChangeEl">
        <ProfileChangeCard ref="profileChangeRef" />
      </div>

      <template v-if="isCampusMember">
        <ContactSettingsCard :key="user.id" />

        <div class="surface-card p-4">
          <HonorArchive :user-id="user.id" />
        </div>

        <!-- 账号绑定只在校内成员登录时显示。 -->
        <AccountBindings />
      </template>

      <SecuritySettings />

      <SessionManager />

      <PushSettings v-if="isCampusMember" />

      <PasswordForm />
    </template>
  </div>
</template>
