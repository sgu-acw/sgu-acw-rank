<script setup lang="ts">
/**
 * 改密码。
 *
 * 没有自助找回：账号以学号为名、没有绑定邮箱，忘了只能找管理员重置。
 * 所以这里要求先验证当前密码，改完其他设备的登录会被踢掉。
 */
import { computed, ref } from 'vue'
import { Button } from './ui/button'
import { Input } from './ui/input'
import { ApiError, authApi } from '../lib/api'
import ActionNotice from './ui/ActionNotice.vue'

const current = ref('')
const next = ref('')
const confirm = ref('')

const submitting = ref(false)
const error = ref('')
const done = ref(false)

const mismatch = computed(() => confirm.value !== '' && next.value !== confirm.value)

const canSubmit = computed(
  () =>
    !submitting.value &&
    current.value !== '' &&
    next.value.length >= 8 &&
    next.value === confirm.value,
)

/** 按钮为何不可点，免得用户对着灰按钮猜。 */
const blockedReason = computed(() => {
  if (submitting.value) return ''
  if (!current.value) return '请填写当前密码'
  if (next.value.length < 8) return '新密码至少 8 位'
  if (mismatch.value) return '两次输入的新密码不一致'
  return ''
})

async function submit() {
  if (!canSubmit.value) return
  submitting.value = true
  error.value = ''
  done.value = false
  try {
    await authApi.changePassword(current.value, next.value)
    done.value = true
    current.value = ''
    next.value = ''
    confirm.value = ''
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '修改失败'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <section class="space-y-3">
    <h2 class="section-title">修改密码</h2>
    <div class="surface-card space-y-4 p-4">
      <ActionNotice :message="error" variant="error" />
      <p v-if="done" class="text-sm text-emerald-700 dark:text-emerald-400">密码已修改，其他设备的登录已退出</p>

      <form class="space-y-3" @submit.prevent="submit">
        <div class="space-y-1.5">
          <label for="current-password" class="text-sm font-medium">当前密码</label>
          <Input id="current-password" v-model="current" type="password" autocomplete="current-password" />
        </div>

        <div class="space-y-1.5">
          <label for="new-password" class="text-sm font-medium">新密码</label>
          <Input id="new-password" v-model="next" type="password" placeholder="至少 8 位" autocomplete="new-password" />
        </div>

        <div class="space-y-1.5">
          <label for="confirm-password" class="text-sm font-medium">再输一次</label>
          <Input id="confirm-password" v-model="confirm" type="password" autocomplete="new-password" />
          <p v-if="mismatch" class="text-xs text-destructive">两次输入不一致</p>
        </div>

        <Button type="submit" :disabled="!canSubmit">{{ submitting ? '提交中…' : '修改密码' }}</Button>

        <p v-if="blockedReason" class="text-xs text-muted-foreground">{{ blockedReason }}</p>
      </form>

      <p class="text-xs text-muted-foreground">
        忘记密码只能找管理员重置——账号以学号为名，没有绑定邮箱，无法自助找回。
      </p>
    </div>
  </section>
</template>
