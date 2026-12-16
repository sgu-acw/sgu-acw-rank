<script setup lang="ts">
/**
 * 成员资料页 `/member?id=N`。
 *
 * 成员名录与详情仅对校内成员开放：先确认登录身份，再挂载 MemberProfileBody，
 * 避免对未登录或校外访客发出 401/403 请求。
 */
import { onMounted, ref } from 'vue'
import AccessGate from './AccessGate.vue'
import MemberProfileBody from './MemberProfileBody.vue'
import { useAuth } from '../lib/auth'

const { user, isCampusMember, ready, ensureLoaded } = useAuth()
const mounted = ref(false)
const userId = ref(0)

onMounted(async () => {
  mounted.value = true
  const fromQuery = new URLSearchParams(window.location.search).get('id')
  if (fromQuery) userId.value = Number(fromQuery)
  await ensureLoaded()
})
</script>

<template>
  <p v-if="!mounted || !ready" class="py-12 text-sm text-muted-foreground">正在读取…</p>

  <AccessGate
    v-else-if="!isCampusMember"
    :mode="user ? 'campus' : 'login'"
    title="成员资料仅对校内成员开放"
  />

  <MemberProfileBody v-else :user-id="userId" />
</template>
