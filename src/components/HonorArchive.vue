<script setup lang="ts">
import MemberName from './MemberName.vue'
import { computed, onUnmounted, ref, watch } from 'vue'
import { ApiError } from '../lib/api'
import { HONOR_FAMILIES, honorDate, honorsApi, type HonorAward } from '../lib/honors'
import { groupHonorContests, type HonorContestGroup } from '../lib/honorGroups'
import { contestHeading, contestMeta, honorCategory, medalKind, type MedalKind } from '../lib/honorPresentation'
import HonorMedal from './HonorMedal.vue'
import ActionNotice from './ui/ActionNotice.vue'
import RefreshButton from './ui/RefreshButton.vue'
import { Button } from './ui/button'
import { Input } from './ui/input'

const props = defineProps<{ userId?: number }>()
const records = ref<HonorAward[]>([])
const loading = ref(false)
const error = ref('')
const search = ref('')
const family = ref('')
const year = ref('')
const medal = ref<MedalKind | ''>('')
const medals = [
  { key: 'gold', label: '金奖 / 一等奖', award: '金奖' },
  { key: 'silver', label: '银奖 / 二等奖', award: '银奖' },
  { key: 'bronze', label: '铜奖 / 三等奖', award: '铜奖' },
  { key: 'honorable', label: '其他奖项', award: '优秀奖' },
] as const
let sequence = 0
const years = computed(() =>
  [...new Set(records.value.map((r) => r.event.occurred_on?.slice(0, 4)).filter(Boolean))]
    .sort().reverse()
)
const matching = computed(() => records.value.filter((r) =>
  (!family.value || r.event.family === family.value) &&
  (!year.value || r.event.occurred_on?.startsWith(year.value)) &&
  (!search.value.trim() || [r.event.title, r.team, r.award, ...r.recipients.map((p) => p.name)]
    .join(' ').toLocaleLowerCase().includes(search.value.trim().toLocaleLowerCase()))
))
const filtered = computed(() => matching.value.filter((r) => !medal.value || medalKind(r.award) === medal.value))
const medalCounts = computed(() => matching.value.reduce((counts, row) => {
  counts[medalKind(row.award)]++
  return counts
}, { gold: 0, silver: 0, bronze: 0, honorable: 0 }))
const availableMedals = computed(() => medals.filter((m) => medalCounts.value[m.key] || medal.value === m.key))
const expandedContests = ref(new Set<string>())
const groups = computed(() => {
  const grouped = new Map<string, HonorContestGroup[]>()
  for (const contest of groupHonorContests(filtered.value)) {
    const key = contest.event.occurred_on?.slice(0, 4) || '日期待补'
    grouped.set(key, [...(grouped.get(key) || []), contest])
  }
  return [...grouped].sort(([a], [b]) => b.localeCompare(a)).map(([year, contests]) => ({
    year, contests, count: contests.reduce((total, contest) => total + contest.count, 0),
  }))
})
function contestMedals(contest: HonorContestGroup) {
  return medals.map((medal) => ({
    ...medal,
    count: contest.rows.reduce((total, row) => total + (medalKind(row.award) === medal.key ? row.count : 0), 0),
  })).filter((medal) => medal.count)
}
function contestSubtitle(contest: HonorContestGroup) {
  const stages = [...new Set(contest.rows.map((row) => contestMeta(row.event).split(' · ')[0]).filter(Boolean))]
  return stages.length === 1 ? stages[0] : ''
}
function toggleContest(key: string, event: Event) {
  // Search reveals every matching result; browsing keeps manually opened groups.
  if (search.value.trim()) return
  if ((event.currentTarget as HTMLElement).hasAttribute('open')) expandedContests.value.add(key)
  else expandedContests.value.delete(key)
}
function clearFilters() { search.value = family.value = year.value = medal.value = '' }
async function load(clear = false) {
  const request = ++sequence
  if (clear) records.value = []
  loading.value = true
  error.value = ''
  try {
    const rows = props.userId === undefined ? await honorsApi.list() : await honorsApi.user(props.userId)
    if (request === sequence) records.value = rows
  } catch (e) {
    if (request === sequence) error.value = e instanceof ApiError ? e.message : '读取获奖记录失败'
  } finally {
    if (request === sequence) loading.value = false
  }
}
watch(() => props.userId, () => { expandedContests.value.clear(); clearFilters(); load(true) }, { immediate: true })
onUnmounted(() => { sequence++ })
</script>

<template>
  <section class="ui-chrome min-w-0" aria-label="历史获奖记录" :aria-busy="loading">
    <header class="page-header mb-4">
      <div>
        <component
          :is="userId === undefined ? 'h1' : 'h2'"
          :class="userId === undefined ? 'page-title' : 'text-base font-semibold tracking-tight'"
        >
          {{ userId === undefined ? '荣誉殿堂' : '历史获奖记录' }}
          <span v-if="records.length" class="ml-1.5 text-sm font-normal tabular-nums text-muted-foreground">{{ records.length }} 项</span>
        </component>
        <p v-if="userId === undefined" class="page-subtitle">历届算法竞赛获奖档案与赛事检索</p>
      </div>
      <RefreshButton :busy="loading" @click="load()" />
    </header>

    <template v-if="userId === undefined">
      <div class="mb-3 grid min-w-0 grid-cols-2 gap-2 sm:grid-cols-[minmax(0,1fr)_180px_140px]">
        <Input v-model="search" class="col-span-2 sm:col-span-1" aria-label="搜索姓名、队伍或赛事" placeholder="搜索姓名、队伍或赛事" />
        <select v-model="family" class="form-select min-w-0" aria-label="赛事">
          <option value="">全部赛事</option>
          <option v-for="(name, key) in HONOR_FAMILIES" :key="key" :value="key">{{ name }}</option>
        </select>
        <select v-model="year" class="form-select min-w-0" aria-label="年份">
          <option value="">全部年份</option>
          <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
        </select>
      </div>
      <div class="mb-4 flex flex-wrap items-center gap-1.5" aria-label="按奖项筛选">
        <button
          type="button"
          class="choice-button"
          :aria-pressed="medal === ''"
          @click="medal = ''"
        >
          全部 <span class="font-mono">{{ matching.length }}</span>
        </button>
        <button
          v-for="item in availableMedals"
          :key="item.key"
          type="button"
          class="choice-button inline-flex items-center gap-1.5"
          :aria-label="`${item.label}：${medalCounts[item.key]} 项`"
          :title="item.label"
          :aria-pressed="medal === item.key"
          @click="medal = medal === item.key ? '' : item.key"
        >
          <HonorMedal :award="item.award" compact />
          <span class="font-mono">{{ medalCounts[item.key] }}</span>
        </button>
      </div>
    </template>

    <ActionNotice :message="error" variant="error" />
    <p v-if="loading && !records.length" class="py-10 text-sm text-muted-foreground" role="status">正在读取获奖记录…</p>
    <div
      v-else-if="(!error || records.length) && !filtered.length"
      class="rounded-lg border border-border/60 px-4 py-10 text-center"
    >
      <p class="text-sm text-muted-foreground">{{ records.length ? '没有找到相关荣誉' : '暂无获奖记录' }}</p>
      <Button v-if="records.length" variant="outline" class="mt-3" @click="clearFilters">清除筛选</Button>
    </div>

    <div v-else-if="filtered.length" class="space-y-6">
      <section v-for="group in groups" :key="group.year" :aria-label="`${group.year} 年获奖`">
        <div class="mb-2 flex items-baseline gap-2">
          <h3 class="text-sm font-medium">{{ group.year }}</h3>
          <span class="text-xs text-muted-foreground">{{ group.count }} 项</span>
        </div>
        <div class="surface-card overflow-hidden">
          <details
            v-for="contest in group.contests"
            :key="contest.key"
            class="border-b border-border/50 last:border-b-0"
            :open="!!search.trim() || expandedContests.has(contest.key)"
            @toggle="toggleContest(contest.key, $event)"
          >
            <summary
              class="row-action flex cursor-pointer list-none flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3 [&::-webkit-details-marker]:hidden"
              :aria-label="`${contestHeading(contest.event)}，${contestSubtitle(contest)}，${honorDate(contest.event)}，${contest.count} 项获奖`"
            >
              <div class="min-w-0 flex-1">
                <h4 class="text-sm font-medium">{{ contestHeading(contest.event) }}</h4>
                <p v-if="contestSubtitle(contest)" class="text-xs text-muted-foreground">{{ contestSubtitle(contest) }}</p>
              </div>
              <div class="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                <span>{{ contest.count }} 项</span>
                <span
                  v-for="item in contestMedals(contest)"
                  :key="item.key"
                  class="inline-flex items-center gap-1"
                  :aria-label="`${item.label} ${item.count} 项`"
                >
                  <HonorMedal :award="item.award" compact /><span class="font-mono">{{ item.count }}</span>
                </span>
              </div>
              <time class="shrink-0 text-right text-xs text-muted-foreground" :datetime="contest.event.occurred_on || undefined">
                {{ contest.event.date_precision === 'day' && contest.event.occurred_on ? honorDate(contest.event).slice(5) : honorDate(contest.event) }}
              </time>
            </summary>
            <div class="border-t border-border/50 bg-muted/20">
              <p class="px-4 pt-3 text-xs leading-relaxed text-muted-foreground">{{ contest.event.title }}</p>
              <div class="mt-1 divide-y divide-border/40">
                <div v-for="row in contest.rows" :key="row.id" class="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5">
                  <HonorMedal :award="row.award" />
                  <div class="min-w-0 flex-1">
                    <p class="text-sm">{{ row.team || honorCategory(row.event.category) || contestHeading(row.event) }}</p>
                    <p v-if="row.team && honorCategory(row.event.category)" class="text-xs text-muted-foreground">
                      {{ honorCategory(row.event.category) }}
                    </p>
                  </div>
                  <div class="flex flex-wrap gap-x-3 text-sm">
                    <span v-for="(recipient, index) in row.recipients" :key="index">
                      <MemberName :name="recipient.name" :signature="recipient.signature" />
                    </span>
                  </div>
                  <a
                    :href="row.source_url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="shrink-0 text-xs text-muted-foreground hover:text-foreground"
                    :aria-label="`查看${row.team || honorCategory(row.event.category) || contestHeading(row.event)}${row.award}获奖来源`"
                    title="查看获奖来源"
                  >
                    来源
                  </a>
                </div>
              </div>
            </div>
          </details>
        </div>
      </section>
    </div>
  </section>
</template>
