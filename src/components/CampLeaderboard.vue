<script setup lang="ts">
import MemberName from './MemberName.vue'
import { computed, ref } from 'vue'
import { Input } from './ui/input'
import type { CampLeaderboardEntry, Platform } from '../lib/api'

const props = defineProps<{
  entries: CampLeaderboardEntry[]
  problems: { platform: Platform | 'learn'; key: string; name?: string }[]
}>()

// 筛选参考练习榜：学院、年级、姓名/学号搜索。纯客户端过滤——榜单已经在手上了。
const college = ref('')
const year = ref<number | null>(null)
const search = ref('')

const scoredProblems = computed(() => props.problems)

const colleges = computed(() =>
  [...new Set(props.entries.map((e) => e.college_name).filter(Boolean))].sort() as string[],
)
const years = computed(() =>
  [...new Set(props.entries.map((e) => e.enroll_year).filter(Boolean))].sort((a, b) => b - a),
)

const hasFilters = computed(() => !!college.value || year.value !== null || !!search.value.trim())

const filtered = computed(() =>
  props.entries.filter((e) => {
    if (college.value && e.college_name !== college.value) return false
    if (year.value !== null && e.enroll_year !== year.value) return false
    const q = search.value.trim().toLowerCase()
    if (q && !(e.display_name.toLowerCase().includes(q) || e.student_id.includes(q))) return false
    return true
  }),
)

function clearFilters() {
  college.value = ''
  year.value = null
  search.value = ''
}
</script>

<template>
  <section class="min-w-0 space-y-2">
    <div class="section-header">
      <div>
        <h2 class="section-title">排行榜</h2>
        <p class="text-xs text-muted-foreground" data-export-hidden>历史完成也计分；同分按学号排序。左右滑动查看每题成绩。</p>
      </div>
      <span class="text-xs text-muted-foreground">
        {{ hasFilters ? `${filtered.length}/${entries.length}` : entries.length }} 人
      </span>
    </div>

    <div class="surface-card min-w-0 overflow-hidden">
      <!-- 筛选条：学院、年级、搜索。导出图不带。 -->
      <div class="flex flex-wrap items-center gap-2 border-b border-border/50 px-3 py-2.5" data-export-hidden>
        <select v-model="college" class="form-select w-auto max-w-full" aria-label="按学院筛选">
          <option value="">全部学院</option>
          <option v-for="c in colleges" :key="c" :value="c">{{ c }}</option>
        </select>
        <select v-model="year" class="form-select w-auto max-w-full" aria-label="按年级筛选">
          <option :value="null">全部年级</option>
          <option v-for="y in years" :key="y" :value="y">{{ y }} 级</option>
        </select>
        <Input v-model="search" type="search" placeholder="姓名 / 学号" aria-label="按姓名或学号筛选" class="w-full sm:w-40" />
        <button
          v-if="hasFilters"
          type="button"
          class="text-xs text-muted-foreground hover:text-foreground"
          @click="clearFilters"
        >
          清除
        </button>
      </div>

      <p v-if="!filtered.length" class="px-4 py-8 text-sm text-muted-foreground">
        {{ entries.length ? '没有符合筛选的成员' : '暂无报名成员的成绩' }}
      </p>
      <div v-else class="overflow-x-auto" tabindex="0" role="region" aria-label="集训排行榜，可横向滚动">
        <table class="camp-leaderboard w-full whitespace-nowrap text-sm">
          <thead>
            <tr class="border-b border-border/50 text-left text-xs text-muted-foreground">
              <th class="px-3 py-2.5 font-medium">#</th>
              <th class="px-3 py-2.5 font-medium">姓名</th>
              <th class="px-3 py-2.5 font-medium">年级</th>
              <th class="px-3 py-2.5 text-right font-medium">过题</th>
              <th v-for="p in scoredProblems" :key="`${p.platform}:${p.key}`" class="px-3 py-2.5 text-center font-mono font-medium" :title="`${p.platform} ${p.name || p.key}`">{{ p.key }}</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-border/50">
            <tr v-for="entry in filtered" :key="entry.user_id" class="row-action">
              <td class="px-3 py-2.5 font-mono text-xs text-muted-foreground">{{ entry.rank }}</td>
              <td class="px-3 py-1">
                <a :href="`/member?id=${entry.user_id}`" class="inline-flex min-h-11 items-center font-medium hover:underline"><MemberName :name="entry.display_name" :signature="entry.signature" /></a>
                <span v-if="entry.class_label" class="ml-2 text-xs text-muted-foreground">{{ entry.class_label }}</span>
              </td>
              <td class="px-3 py-2.5 text-xs text-muted-foreground">{{ entry.enroll_year ? `${entry.enroll_year} 级` : '—' }}</td>
              <td class="px-3 py-2.5 text-right font-mono font-semibold">{{ entry.solved_count }}</td>
              <td v-for="p in scoredProblems" :key="`${p.platform}:${p.key}`" class="px-3 py-2.5 text-center font-mono">
                <span v-if="entry.per_problem[`${p.platform}:${p.key}`]" class="text-emerald-700 dark:text-emerald-400" aria-label="已通过">✓</span>
                <span v-else class="text-muted-foreground/40" aria-label="未通过">·</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>
