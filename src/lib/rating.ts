/**
 * 各平台 Rating 的展示辅助。
 *
 * 各平台的 Rating 不在同一把尺子上，颜色分段也不一样：Codeforces 用 800 一档
 * 的七色，AtCoder 用 400 一档的八色，洛谷/牛客没有通行的分段色（用中性色）。
 * 混用同一套颜色会误导人，所以按平台分开。
 */
import type { Platform } from './api'
import { getRatingHexColor } from './cfapi'

/** 紧凑展示用的平台短名（目录和徽标里用，完整名见 PLATFORM_META）。 */
export const PLATFORM_SHORT_LABEL: Record<Platform, string> = {
  codeforces: 'CF',
  atcoder: 'AtCoder',
  luogu: '洛谷',
  nowcoder: '牛客',
}

/** 平台自己的 Rating 配色；洛谷/牛客没有通行的分段色，返回 null 用中性色。 */
export function platformRatingColor(
  platform: Platform,
  rating: number | null | undefined,
): string | null {
  if (rating == null) return null
  if (platform === 'codeforces') return getRatingHexColor(rating)
  if (platform === 'atcoder') {
    if (rating >= 3200) return '#b0c4de'
    if (rating >= 2800) return '#ff0000'
    if (rating >= 2400) return '#ff8000'
    if (rating >= 2000) return '#c0c000'
    if (rating >= 1600) return '#0000ff'
    if (rating >= 1200) return '#00c0c0'
    if (rating >= 800) return '#008000'
    if (rating >= 400) return '#804000'
    return '#808080'
  }
  return null
}
