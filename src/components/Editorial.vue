<script setup lang="ts">
/**
 * 一道题的题解。
 *
 * 三层内容，默认都是藏着的：
 *
 * - **提示**：逐条显示。看一条、想一想，还不够再点下一条。
 * - **题解**：默认隐藏。很多人点进来只是想拿一条提示，不想被剧透。
 * - **参考代码**：和正文一起公布，默认收起。
 *
 * 未公布的内容服务端根本不返回，所以这里不用做「隐藏」，只需要按
 * 有没有内容来显示状态。
 */
import { computed, ref } from 'vue'
import { renderInline, renderMarkdown } from '../lib/markdown'
import type { EditorialView } from '../lib/api'

const props = defineProps<{ editorial: EditorialView }>()

/**
 * 已经放出几条提示。
 *
 * 用数字而不是布尔量：提示要一条一条给，看一条想一下，不够再点。
 * 一次全放出来和直接给题解区别不大。
 */
const revealedHints = ref(0)
/** 题解默认藏着。 */
const showBody = ref(false)
/** 代码默认收起。 */
const showCode = ref(false)
/** 当前看哪个语言的代码。 */
const lang = ref<'cpp20' | 'py3' | 'java17'>('cpp20')
const copiedCode = ref(false)

async function copyCurrentCode() {
  if (!currentCode.value) return
  try {
    await navigator.clipboard.writeText(currentCode.value)
    copiedCode.value = true
    window.setTimeout(() => {
      copiedCode.value = false
    }, 2000)
  } catch {
    /* 剪贴板权限受限时忽略 */
  }
}

const bodyHtml = computed(() => renderMarkdown(props.editorial.body))

/**
 * hint 渲染后的 HTML。hint 里可能有行内公式（比如 ``$x \le 100$``），
 * 直接输出文本会显示成原文。
 */
const hintsHtml = computed(() => hints.value.map((hint) => renderInline(hint)))

const LANGS = [
  { key: 'cpp20' as const, label: 'C++20' },
  { key: 'py3' as const, label: 'Python 3' },
  { key: 'java17' as const, label: 'Java 17' },
]

const hints = computed(() => props.editorial.hints)
const shownHints = computed(() => hints.value.slice(0, revealedHints.value))
const hasMoreHints = computed(() => revealedHints.value < hints.value.length)
const currentCode = computed(() => props.editorial.code[lang.value] ?? '')

function revealNextHint() {
  if (hasMoreHints.value) revealedHints.value += 1
}

/**
 * 未公布时显示什么。
 *
 * 分三种情况：还在生成、生成失败、已生成但没到公布时间。第三种最常见，
 * 告诉用户几点来看就够了。
 */
const pendingLabel = computed(() => {
  if (props.editorial.status === 'failed') return '题解生成失败'
  if (props.editorial.status === 'pending') return '题解正在生成'
  return null
})

const publishLabel = computed(() => {
  const at = props.editorial.publish_at
  if (!at) return ''
  const date = new Date(at)
  return `${date.getHours()}:${String(date.getMinutes()).padStart(2, '0')}`
})

</script>

<template>
  <div class="space-y-3">
    <!-- 还没到公布时间 -->
    <p
      v-if="!editorial.available"
      class="rounded-md border border-border/60 px-3 py-2.5 text-xs text-muted-foreground"
    >
      <template v-if="pendingLabel">{{ pendingLabel }}</template>
      <template v-else>题解 {{ publishLabel }} 公布</template>
    </p>

    <template v-else>
      <!-- 提示。一条一条放。 -->
      <div v-if="hints.length" class="space-y-1.5">
        <ol v-if="shownHints.length" class="space-y-1.5">
          <li
            v-for="(hint, index) in shownHints"
            :key="index"
            class="flex gap-2 rounded-md border border-border/60 bg-muted/20 px-3 py-2 text-xs leading-relaxed"
          >
            <!-- eslint-disable-next-line vue/no-v-html -- markdown-it 开了 html:false，只会有自己产出的标签 -->
            <span v-html="hintsHtml[index]" />
          </li>
        </ol>

        <button
          v-if="hasMoreHints"
          type="button"
          class="row-action flex w-full items-center gap-1.5 rounded-md px-3 py-2 text-xs font-medium text-muted-foreground"
          @click="revealNextHint"
        >
          {{ revealedHints === 0 ? '看提示' : '下一条提示' }}
          <span class="font-normal text-muted-foreground/60">{{ revealedHints }}/{{ hints.length }}</span>
        </button>
      </div>

      <!-- 题解正文。默认藏着。 -->
      <div>
        <button
          v-if="!showBody"
          type="button"
          class="row-action flex w-full items-center gap-1.5 rounded-md border border-border/60 px-3 py-2 text-xs font-medium text-muted-foreground"
          @click="showBody = true"
        >
          看完整题解
          <span class="ml-auto font-normal text-muted-foreground/60">含做法与推导</span>
        </button>

        <template v-else>
          <button
            type="button"
            class="row-action flex w-full items-center gap-1.5 rounded-md px-3 py-2 text-xs font-medium text-muted-foreground"
            @click="showBody = false"
          >
            题解
            <span class="ml-auto font-normal text-muted-foreground/60">收起</span>
          </button>

          <!-- eslint-disable-next-line vue/no-v-html -- 见上 -->
          <div class="editorial-body mt-1" v-html="bodyHtml" />
        </template>
      </div>

      <!-- 参考代码 -->
      <div>
        <button
          type="button"
          class="row-action flex w-full items-center gap-1.5 rounded-md px-2 py-1.5 text-xs font-medium text-muted-foreground"
          :aria-expanded="showCode"
          @click="showCode = !showCode"
        >
          参考代码
          <span class="ml-auto font-normal text-muted-foreground/60">{{ showCode ? '收起' : '展开' }}</span>
        </button>

        <template v-if="showCode">
          <div class="mt-1.5 flex flex-wrap items-center gap-1.5">
            <div class="segment-tabs" role="group" aria-label="参考代码语言">
              <button
                v-for="item in LANGS"
                :key="item.key"
                type="button"
                class="segment-tab"
                :aria-selected="lang === item.key"
                @click="lang = item.key"
              >
                {{ item.label }}
              </button>
            </div>
            <button
              v-if="currentCode"
              type="button"
              class="ml-auto text-xs text-muted-foreground hover:text-foreground"
              @click="copyCurrentCode"
            >
              {{ copiedCode ? '已复制' : '复制代码' }}
            </button>
          </div>

          <pre
            class="mt-2 overflow-x-auto rounded-md border border-border/60 bg-muted/30 p-3 text-xs leading-relaxed"
          ><code>{{ currentCode }}</code></pre>
        </template>
      </div>
    </template>
  </div>
</template>
