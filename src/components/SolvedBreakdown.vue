<script setup lang="ts">
/**
 * 已过题目的分布（cfviz 风格）：
 *
 * * 平台：各平台已过题数（主号小号取并集），所有平台都有
 * * 难度：按 Codeforces rating 分桶
 * * 标签：出现最多的前几个标签
 *
 * 难度和标签只有 Codeforces 有完整元信息；其他平台没有统一的 rating 和标签
 * 体系，只体现在平台分布里。
 */
import { computed } from 'vue'
import { PLATFORM_META, type SolvedBreakdown } from '../lib/api'
import { getRatingHexColor } from '../lib/cfapi'
import { PLATFORM_SHORT_LABEL } from '../lib/rating'

const props = defineProps<{ solved: SolvedBreakdown }>()

const maxRatingCount = computed(() =>
  Math.max(1, ...props.solved.by_rating.map((bucket) => bucket.count)),
)
const maxTagCount = computed(() => Math.max(1, ...props.solved.by_tag.map((bucket) => bucket.count)))
const maxPlatformCount = computed(() =>
  Math.max(1, ...props.solved.by_platform.map((bucket) => bucket.count)),
)

function widthPct(count: number, max: number): string {
  return `${Math.max(4, Math.round((count / max) * 100))}%`
}
</script>

<template>
  <div class="space-y-5">
    <!-- 平台分布：所有平台都算 -->
    <section v-if="solved.by_platform.length" class="space-y-2">
      <h3 class="text-xs font-medium text-muted-foreground">平台分布</h3>
      <div class="space-y-1.5">
        <div
          v-for="bucket in solved.by_platform"
          :key="bucket.platform"
          class="flex items-center gap-2"
          :title="`${PLATFORM_META[bucket.platform].label} · ${bucket.count} 题`"
        >
          <span class="w-16 shrink-0 truncate text-[11px] text-muted-foreground">
            {{ PLATFORM_SHORT_LABEL[bucket.platform] }}
          </span>
          <div class="h-2.5 min-w-0 flex-1 overflow-hidden rounded-sm bg-muted">
            <div
              class="h-full rounded-sm bg-primary/70"
              :style="{ width: widthPct(bucket.count, maxPlatformCount) }"
            />
          </div>
          <span class="w-8 shrink-0 text-right font-mono text-[11px]">{{ bucket.count }}</span>
        </div>
      </div>
    </section>

    <div
      v-if="solved.by_rating.length || solved.by_tag.length"
      class="grid gap-5 lg:grid-cols-2"
    >
      <!-- 难度分布 -->
      <section v-if="solved.by_rating.length" class="space-y-2">
        <h3 class="text-xs font-medium text-muted-foreground">难度分布</h3>
        <div class="space-y-1.5">
          <div
            v-for="bucket in solved.by_rating"
            :key="bucket.rating"
            class="flex items-center gap-2"
            :title="`${bucket.rating} 分 · ${bucket.count} 题`"
          >
            <span class="w-9 shrink-0 font-mono text-[11px] text-muted-foreground">
              {{ bucket.rating }}
            </span>
            <div class="h-2.5 min-w-0 flex-1 overflow-hidden rounded-sm bg-muted">
              <div
                class="h-full rounded-sm transition-[width]"
                :style="{
                  width: widthPct(bucket.count, maxRatingCount),
                  backgroundColor: getRatingHexColor(bucket.rating),
                }"
              />
            </div>
            <span class="w-6 shrink-0 text-right font-mono text-[11px]">{{ bucket.count }}</span>
          </div>
        </div>
      </section>

      <!-- 标签分布 -->
      <section v-if="solved.by_tag.length" class="space-y-2">
        <h3 class="text-xs font-medium text-muted-foreground">标签分布</h3>
        <div class="space-y-1.5">
          <div
            v-for="bucket in solved.by_tag"
            :key="bucket.tag"
            class="flex items-center gap-2"
            :title="`${bucket.tag} · ${bucket.count} 题`"
          >
            <span class="w-24 shrink-0 truncate text-[11px] text-muted-foreground">
              {{ bucket.tag }}
            </span>
            <div class="h-2.5 min-w-0 flex-1 overflow-hidden rounded-sm bg-muted">
              <div
                class="h-full rounded-sm bg-primary/70"
                :style="{ width: widthPct(bucket.count, maxTagCount) }"
              />
            </div>
            <span class="w-6 shrink-0 text-right font-mono text-[11px]">{{ bucket.count }}</span>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>
