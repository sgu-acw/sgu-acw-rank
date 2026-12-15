<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { Button } from './ui/button'
import { Input } from './ui/input'
import ActionNotice from './ui/ActionNotice.vue'
import { Card, CardContent, CardHeader, CardTitle } from './ui/card'
import { ApiError, type ContactSettings, usersApi } from '../lib/api'

const saved = ref<ContactSettings | null>(null)
const draft = ref<ContactSettings | null>(null)
const loading = ref(false)
const saving = ref(false)
const error = ref('')
const notice = ref('')
const editButton = ref<InstanceType<typeof Button> | null>(null)
const form = ref<HTMLElement | null>(null)
const section = ref<HTMLElement | null>(null)
let requestId = 0

const fields = [
  { key: 'qq', label: 'QQ 号', maxLength: 12, inputmode: 'numeric', type: 'text' },
  { key: 'qq_link', label: 'QQ 好友链接', maxLength: 128, inputmode: 'url', type: 'text', hint: '可选，粘贴 QQ 分享的 https://qm.qq.com/q/… 链接。' },
  { key: 'wechat', label: '微信号', maxLength: 32, inputmode: 'text', type: 'text' },
  { key: 'email', label: '邮箱', maxLength: 254, inputmode: 'email', type: 'email' },
] as const

const normalized = computed(() => {
  if (!draft.value) return null
  const { qq, qq_link, wechat, email, visible } = draft.value
  return { qq: qq.trim(), qq_link: qq_link.trim(), wechat: wechat.trim(), email: email.trim(), visible }
})
const changed = computed(() => {
  const current = normalized.value
  const original = saved.value
  return !!current && !!original && (
    current.visible !== original.visible || fields.some(({ key }) => current[key] !== original[key])
  )
})
const filledFields = computed(() => fields.filter(({ key }) => saved.value?.[key]))

async function load() {
  if (loading.value || draft.value) return
  const request = ++requestId
  loading.value = true
  error.value = ''
  try {
    const data = await usersApi.myContacts()
    if (request === requestId) saved.value = data
  } catch (err) {
    if (request === requestId) error.value = err instanceof ApiError ? err.message : '加载联系方式失败'
  } finally {
    if (request === requestId) loading.value = false
  }
}

async function startEdit() {
  if (!saved.value || draft.value) return
  draft.value = { ...saved.value }
  notice.value = ''
  await nextTick()
  form.value?.querySelector('input')?.focus()
}

async function finishEdit() {
  draft.value = null
  error.value = ''
  await nextTick()
  editButton.value?.$el.focus()
}

async function save() {
  if (!normalized.value || saving.value || !changed.value) return
  const request = ++requestId
  saving.value = true
  error.value = ''
  try {
    const updated = await usersApi.saveMyContacts(normalized.value)
    if (request !== requestId) return
    saved.value = updated
    notice.value = '联系方式已保存'
    await finishEdit()
  } catch (err) {
    if (request === requestId) error.value = err instanceof ApiError ? err.message : '保存联系方式失败'
  } finally {
    if (request === requestId) saving.value = false
  }
}

onMounted(() => {
  void load()
  if (window.location.hash === '#contact-settings') section.value?.scrollIntoView()
})
onUnmounted(() => { requestId++ })
</script>

<template>
  <section id="contact-settings" ref="section" aria-labelledby="contact-settings-title" class="scroll-mt-20">
    <Card>
      <CardHeader class="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0 pb-3">
        <CardTitle id="contact-settings-title" class="text-base">联系方式</CardTitle>
        <Button v-if="saved && !draft" ref="editButton" variant="outline" @click="startEdit">
          编辑联系方式
        </Button>
      </CardHeader>
      <CardContent class="min-w-0 space-y-3">
        <p v-if="loading" role="status" class="text-sm text-muted-foreground">正在读取联系方式…</p>
        <form v-else-if="draft" ref="form" class="space-y-4" @submit.prevent="save">
          <fieldset class="grid min-w-0 gap-4 sm:grid-cols-2" :disabled="saving">
            <legend class="mb-3 text-sm text-muted-foreground">均为选填，清空后保存即可移除。</legend>
            <div v-for="field in fields" :key="field.key" class="min-w-0 space-y-1.5">
              <label :for="`contact-${field.key}`" class="text-sm font-medium">{{ field.label }}</label>
              <Input
                :id="`contact-${field.key}`"
                v-model="draft[field.key]"
                :type="field.type"
                :inputmode="field.inputmode"
                :maxlength="field.maxLength"
                :aria-describedby="'hint' in field ? 'contact-qq-link-help' : undefined"
                autocomplete="off"
                :spellcheck="false"
              />
              <p v-if="'hint' in field" id="contact-qq-link-help" class="text-xs text-muted-foreground">{{ field.hint }}</p>
            </div>
            <label class="flex min-h-11 items-center gap-2 text-sm sm:col-span-2">
              <input v-model="draft.visible" type="checkbox" class="h-4 w-4 shrink-0 accent-primary" />
              在成员资料中向已登录的校内成员展示
            </label>
          </fieldset>
          <ActionNotice :message="error" variant="error" />
          <div class="flex flex-wrap gap-2">
            <Button type="submit" :disabled="saving || !changed">{{ saving ? '保存中…' : '保存联系方式' }}</Button>
            <Button variant="outline" :disabled="saving" @click="finishEdit">取消</Button>
          </div>
        </form>
        <template v-else-if="saved">
          <p class="text-sm text-muted-foreground">
            {{ filledFields.length ? (saved.visible ? '已向校内成员开启展示' : '仅自己可见') : '还未填写联系方式。' }}
          </p>
          <dl v-if="filledFields.length" class="grid min-w-0 gap-3 sm:grid-cols-2">
            <div v-for="field in filledFields" :key="field.key" class="min-w-0">
              <dt class="text-sm font-medium">{{ field.label }}</dt>
              <dd class="mt-1 break-all text-sm text-muted-foreground">{{ saved[field.key] }}</dd>
            </div>
          </dl>
          <ActionNotice :message="notice" />
        </template>
        <template v-else-if="error">
          <ActionNotice :message="error" variant="error" />
          <Button variant="outline" @click="load">重新读取</Button>
        </template>
      </CardContent>
    </Card>
  </section>
</template>
