<script setup lang="ts">
import { confirmAction } from '../lib/confirm'
/**
 * 平台账号绑定。
 *
 * 验证方式是把后端给的一串 ACW-xxxx 填进平台的签名里，再让后端去读。
 * 这证明的是「这个人控制那个账号」，不是「这个人是工作坊的人」——后者需要
 * 学校配合，前者正是绑定真正要确认的事。
 */
import { computed, onMounted, onUnmounted, ref } from 'vue'
import ActionNotice from './ui/ActionNotice.vue'
import { Button } from './ui/button'
import { Input } from './ui/input'
import {
  ApiError,
  PLATFORM_META,
  accountsApi,
  practiceApi,
  type Platform,
  type PlatformAccount,
} from '../lib/api'

const loading = ref(true)
const error = ref('')
const notice = ref('')

const accounts = ref<PlatformAccount[]>([])
const adding = ref(false)
const verifying = ref<number | null>(null)
//: 账号 id → 还要等几秒才能再点验证。后端限流时不只报错，还让按钮走个
//: 倒计时，免得用户以为是坏了而反复点。
const cooldowns = ref<Record<number, number>>({})
let ticker: number | undefined

const newPlatform = ref<Platform>('codeforces')
const newIdentifier = ref('')

const PLATFORMS = Object.keys(PLATFORM_META) as Platform[]

function flash(message: string) {
  notice.value = message
  window.setTimeout(() => {
    if (notice.value === message) notice.value = ''
  }, 3000)
}

//: 刚复制过的账号 id。用来把按钮图标换成对勾，给一个「按下去了」的反馈。
const copiedId = ref<number | null>(null)

/**
 * 复制验证码。
 *
 * navigator.clipboard 只在 https 或 localhost 下可用，而且用户拒绝授权时
 * 会抛错。所以失败时退回到「选中这段文字」，让人自己按 Ctrl+C——
 * 总好过点了没反应。
 */
async function copyToken(account: PlatformAccount) {
  const token = account.verify_token
  if (!token) return

  try {
    await navigator.clipboard.writeText(token)
    copiedId.value = account.id
    window.setTimeout(() => {
      if (copiedId.value === account.id) copiedId.value = null
    }, 1500)
  } catch {
    // 退路：把验证码选中，用户直接按 Ctrl+C 就行。
    const el = document.querySelector(`[data-token="${account.id}"]`)
    if (el) {
      const range = document.createRange()
      range.selectNodeContents(el)
      const selection = window.getSelection()
      selection?.removeAllRanges()
      selection?.addRange(range)
    }
    flash('已选中验证码，按 Ctrl+C 复制')
  }
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    accounts.value = await accountsApi.mine()
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '加载失败'
  } finally {
    loading.value = false
  }
}

async function add() {
  if (!newIdentifier.value.trim()) return
  adding.value = true
  error.value = ''
  try {
    const created = await accountsApi.add(newPlatform.value, newIdentifier.value.trim())
    accounts.value = [...accounts.value, created]
    newIdentifier.value = ''
    flash('已添加，请按提示把验证码填进平台签名')
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '添加失败'
  } finally {
    adding.value = false
  }
}

async function verify(account: PlatformAccount) {
  if (cooldowns.value[account.id] > 0) return

  verifying.value = account.id
  error.value = ''
  try {
    const result = await accountsApi.verify(account.id)
    if (result.account) {
      const index = accounts.value.findIndex((a) => a.id === account.id)
      if (index >= 0) accounts.value[index] = result.account
    }
    if (result.ok) flash('验证通过')
    else error.value = result.detail
  } catch (err) {
    if (err instanceof ApiError && err.status === 429) {
      const wait = err.retryAfter ?? 10
      cooldowns.value = { ...cooldowns.value, [account.id]: wait }
    }
    error.value = err instanceof ApiError ? err.message : '验证失败'
  } finally {
    verifying.value = null
  }
}

async function renew(account: PlatformAccount) {
  try {
    const updated = await accountsApi.renew(account.id)
    const index = accounts.value.findIndex((a) => a.id === account.id)
    if (index >= 0) accounts.value[index] = updated
    flash('已生成新的验证码')
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '生成失败'
  }
}

async function remove(account: PlatformAccount) {
  if (!await confirmAction(`确定解绑 ${PLATFORM_META[account.platform].label} 的 ${account.identifier}？`)) return
  try {
    await accountsApi.remove(account.id)
    accounts.value = accounts.value.filter((a) => a.id !== account.id)
    flash('已解绑')
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '解绑失败'
  }
}

/**
 * 立刻抓一次自己的账号，不等定时任务。
 *
 * 原来这个按钮在首页。它抓的是「自己绑定的账号」，放在账号列表这里
 * 才对得上：谁在刷新、刷新的是什么，一眼能看出来。
 *
 * 每周有次数上限，所以把剩余次数写在按钮上；用完了就禁用，不让人
 * 反复点着试。
 */
const refreshing = ref(false)
const quota = ref<{ limit: number; remaining: number } | null>(null)

/**
 * 至少有一个已验证的账号，刷新才有意义。
 *
 * 否则点了会白扣一次额度（后端只抓已验证的账号，一个都没就 synced=0），
 * 而且因为没失败也没新增，界面什么都不显示，看起来像按钮坏了。
 */
const hasVerified = computed(() => accounts.value.some((a) => a.verified_at))

async function loadQuota() {
  try {
    quota.value = await practiceApi.quota()
  } catch {
    // 拿不到额度不影响绑定管理，静默降级：按钮照常可用，超限时后端会拦。
    quota.value = null
  }
}

async function refreshNow() {
  refreshing.value = true
  error.value = ''
  try {
    const result = await practiceApi.refresh()
    if (result.failures.length) {
      error.value = result.failures.join('；')
    } else {
      flash(result.added > 0 ? `已更新，新增 ${result.added} 题` : '已更新，没有新题')
    }
    // 用后端返回的 remaining 直接更新，不再单独请求一次。
    quota.value = { limit: quota.value?.limit ?? result.remaining, remaining: result.remaining }
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '刷新失败'
    await loadQuota()
  } finally {
    refreshing.value = false
  }
}

onMounted(() => {
  load()
  loadQuota()
  // 每秒把倒计时往下减。用一个 ticker 而不是每个账号一个定时器。
  ticker = window.setInterval(() => {
    const next: Record<number, number> = {}
    let any = false
    for (const [id, seconds] of Object.entries(cooldowns.value)) {
      const left = seconds - 1
      if (left > 0) {
        next[Number(id)] = left
        any = true
      }
    }
    if (any || Object.keys(cooldowns.value).length) cooldowns.value = next
  }, 1000)
})

onUnmounted(() => {
  if (ticker !== undefined) window.clearInterval(ticker)
})
</script>

<template>
  <section class="space-y-3">
    <div class="section-header">
      <h2 class="section-title">平台账号</h2>
      <!-- 手动刷新。放在账号列表旁，剩余次数直接写在按钮上。 -->
      <Button
        v-if="hasVerified"
        variant="outline"
        size="sm"
        :disabled="refreshing || (quota !== null && quota.remaining <= 0)"
        :title="
          quota === null
            ? '立刻抓取一次平台数据'
            : quota.remaining > 0
              ? `本周还剩 ${quota.remaining} 次，每周一重置`
              : '本周次数已用完，下周一重置'
        "
        @click="refreshNow"
      >
        <template v-if="quota === null">刷新数据</template>
        <template v-else-if="quota.remaining > 0">
          刷新数据
          <span class="ml-1 font-normal text-muted-foreground">剩 {{ quota.remaining }} 次</span>
        </template>
        <template v-else>本周已刷完</template>
      </Button>
    </div>

    <ActionNotice :message="error" variant="error" />
    <ActionNotice :message="notice" />

    <p v-if="loading" class="text-sm text-muted-foreground">正在读取…</p>

    <template v-else>
      <p v-if="!accounts.length" class="text-sm text-muted-foreground">暂无已绑定账号</p>

      <div v-else class="surface-card list-divided overflow-hidden">
        <div v-for="account in accounts" :key="account.id" class="space-y-2 px-4 py-3">
          <div class="flex flex-wrap items-center gap-x-2 gap-y-1">
            <span class="text-sm font-medium">{{ PLATFORM_META[account.platform].label }}</span>
            <span class="font-mono text-xs text-muted-foreground">{{ account.identifier }}</span>
            <span v-if="account.verified_at" class="text-xs text-emerald-700 dark:text-emerald-400">已验证</span>
            <span v-else class="text-xs text-muted-foreground">待验证</span>
            <span v-if="account.sync_flag" class="text-xs text-amber-700 dark:text-amber-400">
              {{ account.sync_flag === 'privacy' ? '隐私设置' : '未实名' }}
            </span>

            <div class="ml-auto flex shrink-0 items-center gap-1">
              <Button
                v-if="!account.verified_at"
                size="sm"
                :disabled="verifying === account.id || cooldowns[account.id] > 0"
                @click="verify(account)"
              >
                <template v-if="verifying === account.id">验证中…</template>
                <template v-else-if="cooldowns[account.id] > 0">{{ cooldowns[account.id] }} 秒后可重试</template>
                <template v-else>验证</template>
              </Button>
              <Button variant="ghost" size="sm" class="text-destructive hover:text-destructive" @click="remove(account)">解绑</Button>
            </div>
          </div>

          <p v-if="account.sync_flag === 'privacy'" class="text-xs text-amber-700 dark:text-amber-400">
            平台开了隐私保护，成绩抓不到。去设置里关掉再同步。
          </p>
          <p v-else-if="account.sync_flag === 'unverified'" class="text-xs text-amber-700 dark:text-amber-400">
            账号未实名，平台暂不提供统计数据。
          </p>

          <!-- 待验证时给出具体操作步骤，包括去哪填、填什么。 -->
          <div v-if="!account.verified_at && account.verify_token" class="space-y-1.5">
            <p class="text-xs text-muted-foreground">
              把下面这串填进
              <a
                :href="PLATFORM_META[account.platform].settingsUrl(account.identifier)"
                target="_blank"
                rel="noreferrer"
                class="text-primary hover:underline"
              >
                {{ PLATFORM_META[account.platform].label }} 的「{{ PLATFORM_META[account.platform].field }}」
              </a>
              ，保存后回来点验证。原有内容不用删，加在后面即可。
            </p>
            <p v-if="PLATFORM_META[account.platform].hint" class="text-xs text-muted-foreground">
              {{ PLATFORM_META[account.platform].hint }}
            </p>
            <div class="flex flex-wrap items-center gap-2">
              <button
                :data-token="account.id"
                type="button"
                class="inline-flex min-h-11 items-center gap-1.5 rounded-md border border-border/60 bg-muted/40 px-2 font-mono text-sm transition-colors hover:bg-muted"
                :title="`复制 ${account.verify_token}`"
                @click="copyToken(account)"
              >
                {{ account.verify_token }}
                <span class="text-xs text-muted-foreground">{{ copiedId === account.id ? '已复制' : '复制' }}</span>
              </button>
              <Button variant="ghost" size="sm" @click="renew(account)">换一个</Button>
            </div>
          </div>
        </div>
      </div>

      <div class="space-y-2 border-t border-border/60 pt-3">
        <p class="text-xs font-medium">添加账号</p>
        <div class="flex flex-wrap gap-2">
          <select v-model="newPlatform" aria-label="平台" class="form-select w-auto">
            <option v-for="key in PLATFORMS" :key="key" :value="key">{{ PLATFORM_META[key].label }}</option>
          </select>
          <Input
            v-model="newIdentifier"
            :placeholder="PLATFORM_META[newPlatform].idHint"
            aria-label="平台账号"
            class="min-w-[160px] flex-1 font-mono"
            @keyup.enter="add"
          />
          <Button :disabled="adding || !newIdentifier.trim()" @click="add">{{ adding ? '添加中…' : '添加' }}</Button>
        </div>
        <p class="text-xs text-muted-foreground">同一平台可以绑多个（主号、小号）</p>
      </div>
    </template>
  </section>
</template>
