<script setup lang="ts">
/**
 * 题单里的一道题。详情页和管理页共用。
 *
 * 管理页比详情页多出几个按钮（上移、下移、改备注、移除），用 `editable`
 * 开关控制。两边的显示部分完全一样——题名、题号、平台、难度、标签——
 * 分开写迟早会长歪。
 */
import { computed } from 'vue'
import { Check, Pencil, Trash2, X } from 'lucide-vue-next'
import { difficultyLabel } from '../lib/format'
import { Input } from './ui/input'
import { Button } from './ui/button'
import IconButton from './ui/IconButton.vue'
import { LEARN_PLATFORM, platformLabel, type ProblemEntry } from '../lib/api'

const props = withDefaults(
  defineProps<{
    problem: ProblemEntry
    /** 显示完成状态。未登录时关掉——进度是个人数据。 */
    showProgress?: boolean
    /** 显示管理按钮。 */
    editable?: boolean
    /** 编辑中的备注，由父组件控制。 */
    editingNote?: boolean
    noteDraft?: string
    /** 来源标记：题单/集训点进题库题时拼到链接上，做题页按它渲染返回目标。 */
    from?: string
  }>(),
  {
    showProgress: true,
    editable: false,
    editingNote: false,
    noteDraft: '',
  },
)

const isInternal = computed(() => props.problem.platform === LEARN_PLATFORM)
const targetHref = computed(() =>
  isInternal.value && props.from ? `${props.problem.url}&from=${props.from}` : props.problem.url,
)

const emit = defineEmits<{
  editNote: []
  saveNote: []
  cancelNote: []
  remove: []
  'update:noteDraft': [value: string]
}>()


</script>

<template>
  <div class="flex min-w-0 items-start gap-3 px-4 py-3">
    <!-- 完成状态。未登录时整块不渲染，避免显示成「全都没做」。 -->
    <span
      v-if="showProgress"
      class="mt-0.5 w-4 shrink-0 text-xs"
      :class="problem.done ? 'text-emerald-700 dark:text-emerald-400' : 'text-muted-foreground/50'"
      :title="problem.done ? '已解决' : '未解决'"
    >
      {{ problem.done ? '✓' : '·' }}
    </span>

    <div class="min-w-0 flex-1">
      <div class="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
        <a
          :href="targetHref"
          :target="isInternal ? undefined : '_blank'"
          :rel="isInternal ? undefined : 'noreferrer'"
          class="text-sm font-medium underline-offset-4 hover:underline"
        >
          {{ problem.name || problem.key }}
        </a>
        <span v-if="problem.platform !== LEARN_PLATFORM" class="shrink-0 font-mono text-xs text-muted-foreground">
          {{ problem.key }}
        </span>
        <span class="shrink-0 text-xs text-muted-foreground">{{ platformLabel(problem.platform) }}</span>
        <span
          v-if="difficultyLabel(problem.platform, problem.rating)"
          class="shrink-0 font-mono text-xs text-muted-foreground"
        >
          {{ difficultyLabel(problem.platform, problem.rating) }}
        </span>
      </div>

      <!-- 抓不到题目信息时说清原因，比空着让人以为是 bug 好 -->
      <p v-if="problem.missing_reason" class="mt-0.5 text-xs text-amber-700 dark:text-amber-400">
        {{ problem.missing_reason }}
      </p>

      <!-- 备注。管理页可以就地改。 -->
      <div v-if="editingNote" class="mt-1.5 flex items-center gap-1.5">
        <Input
          :model-value="noteDraft"
          placeholder="备注，如「这题的重点是边界」"
          class="flex-1"
          @update:model-value="emit('update:noteDraft', $event)"
          @keyup.enter="emit('saveNote')"
        />
        <Button size="sm" @click="emit('saveNote')">
          <Check class="h-3.5 w-3.5" />
        </Button>
        <Button variant="ghost" size="sm" @click="emit('cancelNote')">
          <X class="h-3.5 w-3.5" />
        </Button>
      </div>
      <p v-else-if="problem.note" class="mt-0.5 text-xs text-muted-foreground">{{ problem.note }}</p>

      <p v-if="problem.tags.length" class="mt-0.5 text-xs text-muted-foreground">
        {{ problem.tags.join(' · ') }}
      </p>
    </div>

    <!-- 管理按钮。排序靠拖拽，所以没有上移下移。 -->
    <div v-if="editable" class="flex shrink-0 items-center gap-0.5">
      <IconButton label="改备注" @click="emit('editNote')">
        <Pencil class="h-3.5 w-3.5" />
      </IconButton>
      <IconButton label="从题单移除" destructive @click="emit('remove')">
        <Trash2 class="h-3.5 w-3.5" />
      </IconButton>
    </div>
  </div>
</template>
