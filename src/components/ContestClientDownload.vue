<script setup lang="ts">
/**
 * 竞赛监考客户端下载页（公开可访问，无需登录）。
 *
 * 安装包托管在 Cloudflare R2（https://contest-dl.zh314.xyz），页面挂载后会拉取
 * R2 上的 latest.json 自动感知新版本，并以内置的当前版本清单作为首屏兜底。
 */
import { computed, onMounted, onUnmounted, ref } from 'vue'
import {
  Check,
  Copy,
  Download,
  ExternalLink,
  HardDriveDownload,
  Laptop,
  ShieldCheck,
  Terminal,
} from 'lucide-vue-next'
import ActionNotice from './ui/ActionNotice.vue'
import Button from './ui/button/Button.vue'
import RefreshButton from './ui/RefreshButton.vue'

type OsKey = 'windows' | 'macos' | 'linux'
type OsFilter = 'all' | OsKey

interface ReleaseAsset {
  id: string
  os: OsKey
  arch: string
  label: string
  note: string
  recommended: boolean
  filename: string
  size: number
  sha256: string
  url: string
  github_url: string
}

interface ReleaseManifest {
  version: string
  tag: string
  published_at: string
  release_url: string
  sha256sums_url: string
  assets: ReleaseAsset[]
}

const R2_BASE = 'https://contest-dl.zh314.xyz'
const MANIFEST_URL = `${R2_BASE}/latest.json`

const FALLBACK_MANIFEST: ReleaseManifest = {
  version: '0.2.6',
  tag: 'v0.2.6',
  published_at: '2026-11-28T12:05:25Z',
  release_url: 'https://github.com/sgu-acw/sgu-acw-contest/releases/tag/v0.2.6',
  sha256sums_url: `${R2_BASE}/releases/v0.2.6/SHA256SUMS.txt`,
  assets: [
    {
      id: 'win-x64',
      os: 'windows',
      arch: 'x64',
      label: 'Windows 10 / 11 (64 位)',
      note: '主流 Intel / AMD 电脑推荐',
      recommended: true,
      filename: 'SGU-ACW-Contest-v0.2.6-win-x64.zip',
      size: 121070632,
      sha256: '0dc795d960341a16091d723a776a758e8f1acdcc577f36da',
      url: `${R2_BASE}/releases/v0.2.6/SGU-ACW-Contest-v0.2.6-win-x64.zip`,
      github_url: 'https://github.com/sgu-acw/sgu-acw-contest/releases/download/v0.2.6/SGU-ACW-Contest-v0.2.6-win-x64.zip',
    },
    {
      id: 'win-arm64',
      os: 'windows',
      arch: 'arm64',
      label: 'Windows 10 / 11 (ARM64)',
      note: '骁龙等 ARM 笔记本',
      recommended: false,
      filename: 'SGU-ACW-Contest-v0.2.6-win-arm64.zip',
      size: 121434177,
      sha256: '3f544a257bd6a33ed11eb94d383d95e1a7456706c3b4b7a35418b81d18f62faa',
      url: `${R2_BASE}/releases/v0.2.6/SGU-ACW-Contest-v0.2.6-win-arm64.zip`,
      github_url: 'https://github.com/sgu-acw/sgu-acw-contest/releases/download/v0.2.6/SGU-ACW-Contest-v0.2.6-win-arm64.zip',
    },
    {
      id: 'win7-x64',
      os: 'windows',
      arch: 'win7-x64',
      label: 'Windows 7 兼容版 (64 位)',
      note: '旧机房 Win7 64 位专用',
      recommended: false,
      filename: 'SGU-ACW-Contest-v0.2.6-win7-x64.zip',
      size: 97208104,
      sha256: '8b21bf2006a87f9d29de6e2b25eea9f356863ce8ed9e907873440ac2f5fc6835',
      url: `${R2_BASE}/releases/v0.2.6/SGU-ACW-Contest-v0.2.6-win7-x64.zip`,
      github_url: 'https://github.com/sgu-acw/sgu-acw-contest/releases/download/v0.2.6/SGU-ACW-Contest-v0.2.6-win7-x64.zip',
    },
    {
      id: 'win7-ia32',
      os: 'windows',
      arch: 'win7-ia32',
      label: 'Windows 7 兼容版 (32 位)',
      note: '旧机房 Win7 32 位专用',
      recommended: false,
      filename: 'SGU-ACW-Contest-v0.2.6-win7-ia32.zip',
      size: 91355038,
      sha256: '1a66bdc23dc319d17cd1ffee0247067aeac3ae5d9440865b64c8af830d5581f7',
      url: `${R2_BASE}/releases/v0.2.6/SGU-ACW-Contest-v0.2.6-win7-ia32.zip`,
      github_url: 'https://github.com/sgu-acw/sgu-acw-contest/releases/download/v0.2.6/SGU-ACW-Contest-v0.2.6-win7-ia32.zip',
    },
    {
      id: 'macos-arm64',
      os: 'macos',
      arch: 'arm64',
      label: 'macOS (Apple Silicon)',
      note: 'M1 / M2 / M3 / M4 芯片',
      recommended: true,
      filename: 'SGU-ACW-Contest-v0.2.6-macos-arm64.zip',
      size: 107326376,
      sha256: '1654a6d567a3e2bf4e95674a4bd581a1a2720bde851ef6fa7f9f26d0d48ed0b4',
      url: `${R2_BASE}/releases/v0.2.6/SGU-ACW-Contest-v0.2.6-macos-arm64.zip`,
      github_url: 'https://github.com/sgu-acw/sgu-acw-contest/releases/download/v0.2.6/SGU-ACW-Contest-v0.2.6-macos-arm64.zip',
    },
    {
      id: 'macos-x64',
      os: 'macos',
      arch: 'x64',
      label: 'macOS (Intel)',
      note: 'Intel 处理器 Mac',
      recommended: false,
      filename: 'SGU-ACW-Contest-v0.2.6-macos-x64.zip',
      size: 111811212,
      sha256: '3e52a9ee8869435ace7abcbeaba8577e2b646da1aa0fe858608e4456d0172fbd',
      url: `${R2_BASE}/releases/v0.2.6/SGU-ACW-Contest-v0.2.6-macos-x64.zip`,
      github_url: 'https://github.com/sgu-acw/sgu-acw-contest/releases/download/v0.2.6/SGU-ACW-Contest-v0.2.6-macos-x64.zip',
    },
    {
      id: 'linux-x64',
      os: 'linux',
      arch: 'x64',
      label: 'Linux (x86_64)',
      note: '通用便携 tar.gz（建议 X11）',
      recommended: true,
      filename: 'SGU-ACW-Contest-v0.2.6-linux-x64.tar.gz',
      size: 110967634,
      sha256: 'b324b56dcb59975bcdb47c140d328958ab91c71733f3ad73234379bbf4bc0668',
      url: `${R2_BASE}/releases/v0.2.6/SGU-ACW-Contest-v0.2.6-linux-x64.tar.gz`,
      github_url: 'https://github.com/sgu-acw/sgu-acw-contest/releases/download/v0.2.6/SGU-ACW-Contest-v0.2.6-linux-x64.tar.gz',
    },
    {
      id: 'linux-arm64',
      os: 'linux',
      arch: 'arm64',
      label: 'Linux (ARM64)',
      note: 'ARM64 便携 tar.gz',
      recommended: false,
      filename: 'SGU-ACW-Contest-v0.2.6-linux-arm64.tar.gz',
      size: 111114137,
      sha256: '93f426a89cde76241133d93c1888e25b34a22f19033415afd01a067d85587c35',
      url: `${R2_BASE}/releases/v0.2.6/SGU-ACW-Contest-v0.2.6-linux-arm64.tar.gz`,
      github_url: 'https://github.com/sgu-acw/sgu-acw-contest/releases/download/v0.2.6/SGU-ACW-Contest-v0.2.6-linux-arm64.tar.gz',
    },
  ],
}

const MACOS_FIX_CMD = [
  'xattr -cr /Applications/SGU-ACW-Contest.app',
  'codesign --force --deep --sign - /Applications/SGU-ACW-Contest.app',
].join('\n')

const manifest = ref<ReleaseManifest>(FALLBACK_MANIFEST)
const refreshing = ref(false)
const detectedOs = ref<OsKey | null>(null)
const osFilter = ref<OsFilter>('all')
const copiedKey = ref('')
const notice = ref<{ message: string; variant: 'success' | 'info' | 'error' }>({
  message: '',
  variant: 'success',
})

let noticeTimer: ReturnType<typeof setTimeout> | null = null
let activeRequest = 0
let abortController: AbortController | null = null

const osTabs: Array<{ key: OsFilter; label: string }> = [
  { key: 'all', label: '全部平台' },
  { key: 'windows', label: 'Windows' },
  { key: 'macos', label: 'macOS' },
  { key: 'linux', label: 'Linux' },
]

function flashNotice(message: string, variant: 'success' | 'info' | 'error' = 'success') {
  notice.value = { message, variant }
  if (noticeTimer) clearTimeout(noticeTimer)
  noticeTimer = setTimeout(() => {
    if (notice.value.message === message) {
      notice.value = { message: '', variant: 'success' }
    }
  }, 3200)
}

function detectClientOs(): OsKey | null {
  const ua = navigator.userAgent.toLowerCase()
  const platform = (navigator.platform || '').toLowerCase()
  if (ua.includes('android') || ua.includes('iphone') || ua.includes('ipad')) return null
  if (platform.includes('mac') || ua.includes('macintosh') || ua.includes('mac os')) return 'macos'
  if (platform.includes('win') || ua.includes('windows')) return 'windows'
  if (platform.includes('linux') || ua.includes('linux')) return 'linux'
  return null
}

function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return '—'
  const mb = bytes / (1024 * 1024)
  if (mb >= 100) return `${mb.toFixed(0)} MB`
  return `${mb.toFixed(1)} MB`
}

function formatDate(iso: string): string {
  const dt = new Date(iso)
  if (Number.isNaN(dt.getTime())) return iso
  return dt.toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' })
}

const recommendedAssets = computed<ReleaseAsset[]>(() => {
  const target = detectedOs.value
  if (!target) return []
  const list = manifest.value.assets.filter((a) => a.os === target)
  if (target === 'macos') {
    // 浏览器在 Apple Silicon Mac 上通常仍上报 MacIntel，同时给出 M 系列与 Intel 两个选项避免下错
    return list
  }
  const primary = list.find((a) => a.recommended) ?? list[0]
  return primary ? [primary] : []
})

const filteredAssets = computed<ReleaseAsset[]>(() => {
  if (osFilter.value === 'all') return manifest.value.assets
  return manifest.value.assets.filter((a) => a.os === osFilter.value)
})

const osGroupTitle = (os: OsKey) => (os === 'windows' ? 'Windows' : os === 'macos' ? 'macOS' : 'Linux')

async function loadManifest(silent = false) {
  const seq = ++activeRequest
  abortController?.abort()
  abortController = new AbortController()
  refreshing.value = true
  try {
    const resp = await fetch(MANIFEST_URL, {
      cache: 'no-cache',
      signal: abortController.signal,
    })
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
    const data = (await resp.json()) as Partial<ReleaseManifest>
    if (seq !== activeRequest) return
    if (data && typeof data.version === 'string' && Array.isArray(data.assets) && data.assets.length > 0) {
      manifest.value = data as ReleaseManifest
      if (!silent) {
        flashNotice(`已刷新至最新版本 v${data.version}`, 'success')
      }
    }
  } catch (err) {
    if ((err as Error).name === 'AbortError' || seq !== activeRequest) return
    if (!silent) {
      flashNotice('未能拉取最新清单，当前展示内置版本信息', 'info')
    }
  } finally {
    if (seq === activeRequest) {
      refreshing.value = false
    }
  }
}

async function copyText(key: string, text: string, label: string) {
  try {
    await navigator.clipboard.writeText(text)
    copiedKey.value = key
    flashNotice(`已复制 ${label}`, 'success')
    setTimeout(() => {
      if (copiedKey.value === key) copiedKey.value = ''
    }, 2000)
  } catch {
    flashNotice('剪贴板写入失败，请手动选中复制', 'error')
  }
}

onMounted(() => {
  detectedOs.value = detectClientOs()
  if (detectedOs.value) {
    osFilter.value = detectedOs.value
  }
  void loadManifest(true)
})

onUnmounted(() => {
  activeRequest++
  abortController?.abort()
  if (noticeTimer) clearTimeout(noticeTimer)
})
</script>

<template>
  <div class="page-shell max-w-5xl">
    <header class="page-header flex flex-wrap items-start justify-between gap-3">
      <div class="min-w-0">
        <h1 class="page-title flex items-center gap-2">
          <HardDriveDownload class="h-5 w-5 text-muted-foreground" />
          竞赛客户端下载
        </h1>
        <p class="page-subtitle">
          算法竞赛工作坊赛事专用桌面端 · 节点直连下载（Cloudflare R2）
        </p>
      </div>
      <div class="flex shrink-0 items-center gap-2">
        <span class="rounded-md border border-border/60 bg-muted/50 px-2.5 py-1.5 font-mono text-xs text-foreground">
          v{{ manifest.version }}
        </span>
        <RefreshButton :loading="refreshing" label="检查更新" @click="loadManifest(false)" />
      </div>
    </header>

    <ActionNotice :message="notice.message" :variant="notice.variant" />

    <!-- 本机推荐下载卡片 -->
    <section v-if="recommendedAssets.length > 0" class="surface-card space-y-4 p-5">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="flex items-center gap-2 text-sm font-medium text-foreground">
          <Laptop class="h-4 w-4 text-muted-foreground" />
          <span>为当前设备推荐（{{ osGroupTitle(recommendedAssets[0].os) }}）</span>
        </div>
        <span class="text-xs text-muted-foreground">
          发布于 {{ formatDate(manifest.published_at) }}
        </span>
      </div>

      <div class="grid gap-3" :class="recommendedAssets.length > 1 ? 'sm:grid-cols-2' : 'grid-cols-1'">
        <div
          v-for="asset in recommendedAssets"
          :key="asset.id"
          class="flex flex-col justify-between gap-3 rounded-lg border border-border/70 bg-background/70 p-4 sm:flex-row sm:items-center"
        >
          <div class="min-w-0 space-y-1">
            <p class="text-sm font-semibold text-foreground">{{ asset.label }}</p>
            <p class="text-xs text-muted-foreground">
              {{ asset.note }} · <span class="font-mono">{{ formatBytes(asset.size) }}</span>
            </p>
          </div>
          <div class="flex shrink-0 flex-wrap items-center gap-2">
            <a
              :href="asset.url"
              download
              class="inline-flex h-11 items-center justify-center gap-2 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
            >
              <Download class="h-4 w-4" />
              立即下载
            </a>
            <a
              :href="asset.github_url"
              target="_blank"
              rel="noreferrer"
              class="inline-flex h-11 items-center justify-center gap-1.5 rounded-md border border-input bg-card px-3 text-xs font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
            >
              GitHub 备用
              <ExternalLink class="h-3.5 w-3.5" />
            </a>
          </div>
        </div>
      </div>
    </section>

    <!-- 全平台安装包列表 -->
    <section class="space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-1.5" role="group" aria-label="按操作系统筛选安装包">
          <button
            v-for="tab in osTabs"
            :key="tab.key"
            type="button"
            class="choice-button"
            :aria-pressed="osFilter === tab.key"
            @click="osFilter = tab.key"
          >
            {{ tab.label }}
          </button>
        </div>

        <div class="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
          <a
            :href="manifest.sha256sums_url"
            target="_blank"
            rel="noreferrer"
            class="inline-flex items-center gap-1 hover:text-foreground hover:underline"
          >
            <ShieldCheck class="h-3.5 w-3.5" />
            SHA256SUMS.txt
          </a>
          <a
            :href="manifest.release_url"
            target="_blank"
            rel="noreferrer"
            class="inline-flex items-center gap-1 hover:text-foreground hover:underline"
          >
            GitHub Release 说明
            <ExternalLink class="h-3.5 w-3.5" />
          </a>
        </div>
      </div>

      <div class="surface-card divide-y divide-border/60 overflow-hidden">
        <div
          v-for="asset in filteredAssets"
          :key="asset.id"
          class="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
        >
          <div class="min-w-0 space-y-1">
            <div class="flex flex-wrap items-center gap-2">
              <span class="text-sm font-medium text-foreground">{{ asset.label }}</span>
              <span
                v-if="asset.recommended"
                class="rounded border border-border/70 bg-muted/60 px-1.5 py-0.5 text-[11px] font-medium text-foreground"
              >
                推荐
              </span>
            </div>
            <p class="text-xs text-muted-foreground">{{ asset.note }}</p>
            <div class="flex flex-wrap items-center gap-x-3 gap-y-1 pt-0.5 font-mono text-[11px] text-muted-foreground">
              <span class="break-all">{{ asset.filename }}</span>
              <span>{{ formatBytes(asset.size) }}</span>
              <button
                type="button"
                class="inline-flex items-center gap-1 text-muted-foreground hover:text-foreground"
                :title="`复制完整 SHA-256：${asset.sha256}`"
                @click="copyText(asset.id, asset.sha256, `${asset.filename} 的 SHA-256`)"
              >
                <Check v-if="copiedKey === asset.id" class="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
                <Copy v-else class="h-3 w-3" />
                <span>SHA-256: {{ asset.sha256.slice(0, 12) }}…</span>
              </button>
            </div>
          </div>

          <div class="flex shrink-0 flex-wrap items-center gap-2">
            <a
              :href="asset.url"
              download
              class="inline-flex h-10 items-center justify-center gap-1.5 rounded-md bg-primary px-3.5 text-xs font-medium text-primary-foreground transition-colors hover:bg-primary/90"
            >
              <Download class="h-3.5 w-3.5" />
              下载安装包
            </a>
            <a
              :href="asset.github_url"
              target="_blank"
              rel="noreferrer"
              class="inline-flex h-10 items-center justify-center gap-1 rounded-md border border-input bg-card px-3 text-xs text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
            >
              GitHub 备用
              <ExternalLink class="h-3 w-3" />
            </a>
          </div>
        </div>
      </div>
    </section>

    <!-- 安装与首次启动说明 -->
    <section class="surface-card space-y-5 p-5">
      <div class="flex items-center gap-2">
        <Terminal class="h-4 w-4 text-muted-foreground" />
        <h2 class="text-sm font-semibold tracking-tight text-foreground">安装与首次运行说明</h2>
      </div>

      <div class="grid gap-5 md:grid-cols-3">
        <div class="space-y-1.5 text-xs leading-relaxed">
          <h3 class="font-medium text-foreground">Windows</h3>
          <p class="text-muted-foreground">
            下载 <code class="font-mono text-foreground">.zip</code> 后解压至任意路径（建议英文目录），双击运行
            <code class="font-mono text-foreground">SGU-ACW-Contest.exe</code>。
          </p>
          <p class="text-muted-foreground">
            若出现 Windows SmartScreen 安全提醒，点击「更多信息 → 仍要运行」。老机房 Windows 7 系统请下载对应的「Windows 7 兼容版」。
          </p>
        </div>

        <div class="space-y-2 text-xs leading-relaxed">
          <h3 class="font-medium text-foreground">macOS</h3>
          <p class="text-muted-foreground">
            解压后将 <code class="font-mono text-foreground">SGU-ACW-Contest.app</code> 拖入「应用程序」。因未配置 Apple 开发者签名，首次打开前请在「终端」执行：
          </p>
          <div class="rounded-md border border-border/70 bg-muted/40 p-2.5">
            <pre class="overflow-x-auto font-mono text-[11px] leading-relaxed text-foreground"><code>{{ MACOS_FIX_CMD }}</code></pre>
            <div class="mt-2 flex justify-end">
              <Button
                variant="outline"
                size="sm"
                @click="copyText('macos-cmd', MACOS_FIX_CMD, 'macOS 首次启动命令')"
              >
                <Check v-if="copiedKey === 'macos-cmd'" class="mr-1.5 h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                <Copy v-else class="mr-1.5 h-3.5 w-3.5" />
                {{ copiedKey === 'macos-cmd' ? '已复制' : '复制命令' }}
              </Button>
            </div>
          </div>
          <p class="text-muted-foreground">
            赛前环境检查要求开启「系统设置 → 隐私与安全性 → 录屏与系统录音」权限，授权后按系统提示重新打开客户端即可。
          </p>
        </div>

        <div class="space-y-1.5 text-xs leading-relaxed">
          <h3 class="font-medium text-foreground">Linux</h3>
          <p class="text-muted-foreground">
            解压 <code class="font-mono text-foreground">.tar.gz</code> 后直接运行目录内的客户端可执行文件。
          </p>
          <p class="text-muted-foreground">
            建议使用 X11 桌面会话以启用完整的窗口核查功能；Wayland 会话下部分系统级窗口检测将受限。
          </p>
        </div>
      </div>
    </section>
  </div>
</template>
