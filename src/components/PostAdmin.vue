<script setup lang="ts">
import MemberName from './MemberName.vue'
import { confirmAction } from '../lib/confirm'
/**
 * 文章管理。
 *
 * 左边是列表（新建在上），右边是编辑区：标题、slug、排序、正文
 * （所见即所得编辑器）、弹窗开关、上下架、删除。
 *
 * 弹窗开关做成一个明确的分区：「设为公告」意味着全站弹窗，和「文章
 * 本身写得好不好」是两件事，不混在一个表单里。
 */
import { computed, onMounted, onUnmounted, ref } from 'vue'
import {
  ArrowLeft,
  Bell,
  Check,
  Eye,
  EyeOff,
  Loader2,
  Megaphone,
  Plus,
  Trash2,
} from 'lucide-vue-next'
import ActionNotice from './ui/ActionNotice.vue'
import RefreshButton from './ui/RefreshButton.vue'
import IconButton from './ui/IconButton.vue'
import { Button } from './ui/button'
import { Card, CardContent, CardHeader, CardTitle } from './ui/card'
import { Input } from './ui/input'
import AdminWorkspaceNav from './AdminWorkspaceNav.vue'
import PostAttachmentsEditor from './PostAttachmentsEditor.vue'
import PostEditor from './PostEditor.vue'
import {
  ApiError,
  postAdminApi,
  type AdminPostDetail,
  type AdminPostSummary,
  type PostAttachment,
} from '../lib/api'
import PushDialog from './PushDialog.vue'
import { useAuth } from '../lib/auth'

const { user, isAdmin, ensureLoaded } = useAuth()

// ------------------------------------------------------------------ 推送

const pushOpen = ref(false)

const posts = ref<AdminPostSummary[]>([])
const loading = ref(true)
const loaded = ref(false)
const error = ref('')
const notice = ref('')

const activeId = ref<number | null>(null)
const detail = ref<AdminPostDetail | null>(null)
const detailLoading = ref(false)

// 新建/编辑
const editing = ref(false)
const editTitle = ref('')
const editSlug = ref('')
const editSort = ref(0)
const editBody = ref('')
const editAttachments = ref<PostAttachment[]>([])
const savedAttachments = ref<PostAttachment[]>([])
const attachmentVersion = ref<string>()
const attachmentEditorKey = ref(0)
const uploadState = ref<'idle' | 'uploading' | 'failed'>('idle')
const saving = ref(false)

// 弹窗
const popupUntil = ref('')
const togglingPopup = ref(false)
// 新建时直接发成公告
const createAsPopup = ref(false)

const isEditingExisting = computed(() => activeId.value !== null)
const busy = computed(() => saving.value || togglingPopup.value || uploadState.value === 'uploading')
const attachmentsChanged = computed(() => editAttachments.value.length !== savedAttachments.value.length
  || editAttachments.value.some((file, index) => {
    const saved = savedAttachments.value[index]
    return file.id !== saved?.id || file.visibility !== saved.visibility
  }))
const dirty = computed(() => attachmentsChanged.value || uploadState.value !== 'idle' || (detail.value
  ? editTitle.value !== detail.value.title || editBody.value !== detail.value.body || editSort.value !== detail.value.sort_order
  : editing.value && !!(editTitle.value || editBody.value || editSlug.value || createAsPopup.value)))
let requestId = 0
let disposed = false

function resetAttachments(source?: AdminPostDetail) {
  savedAttachments.value = source?.attachments ?? []
  editAttachments.value = [...savedAttachments.value]
  attachmentVersion.value = source?.updated_at
  uploadState.value = 'idle'
  attachmentEditorKey.value++
}
async function mayLeave() {
  return !dirty.value || await confirmAction('文章还有未保存的修改，离开后会丢失。', '放弃修改？')
}
function beforeUnload(event: Event) { if (dirty.value) event.preventDefault() }
async function refresh() { if (!busy.value && !loading.value) await load() }

/**
 * 列表排序：默认和首页一致（排序值大的在前，同值按发布时间倒序），
 * 可切到纯时间序找最新改的。
 */
const sortMode = ref<'front' | 'time'>('front')
const sortedPosts = computed(() => {
  const rows = [...posts.value]
  if (sortMode.value === 'time') {
    rows.sort((a, b) => b.created_at.localeCompare(a.created_at))
  } else {
    rows.sort(
      (a, b) => b.sort_order - a.sort_order || b.created_at.localeCompare(a.created_at),
    )
  }
  return rows
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    posts.value = await postAdminApi.list()
    if (activeId.value) await loadDetail(activeId.value, !dirty.value)
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '加载失败'
  } finally {
    loading.value = false
    loaded.value = true
  }
}

async function loadDetail(id: number, resetForm = true) {
  const token = ++requestId
  detailLoading.value = !detail.value
  try {
    const data = await postAdminApi.detail(id)
    if (disposed || token !== requestId || activeId.value !== id) return
    const shouldReset = resetForm && (!detail.value || !dirty.value)
    detail.value = data
    if (!shouldReset) return
    editTitle.value = detail.value.title
    editSlug.value = detail.value.slug
    editSort.value = detail.value.sort_order
    editBody.value = detail.value.body
    resetAttachments(detail.value)
    popupUntil.value = detail.value.popup_until
      ? toLocalInput(detail.value.popup_until)
      : ''
    editing.value = false
  } catch (err) {
    if (token === requestId) error.value = err instanceof ApiError ? err.message : '加载失败'
  } finally {
    if (token === requestId) detailLoading.value = false
  }
}

async function select(id: number) {
  const previous = activeId.value
  if (busy.value || !await mayLeave() || busy.value || activeId.value !== previous) return
  activeId.value = id
  // 先把上一篇的内容清掉再让编辑器重 mount——detail/editBody 不先清
  // 的话，新编辑器 defaultValue 会吃到旧篇的正文（串扰）。
  detail.value = null
  editBody.value = ''
  resetAttachments()
  editing.value = false
  void loadDetail(id)
}

async function startNew() {
  const previous = activeId.value
  if (busy.value || !await mayLeave() || busy.value || activeId.value !== previous) return
  ++requestId; detailLoading.value = false; error.value = ''; notice.value = ''
  activeId.value = null
  detail.value = null
  editTitle.value = ''
  editSlug.value = ''
  editSort.value = 0
  editBody.value = ''
  resetAttachments()
  createAsPopup.value = false
  popupUntil.value = ''
  editing.value = true
}

async function backToList() {
  const previous = activeId.value
  if (busy.value || !await mayLeave() || busy.value || activeId.value !== previous) return
  ++requestId; detailLoading.value = false
  activeId.value = null
  detail.value = null
  editing.value = false
  resetAttachments()
}

function toLocalInput(iso: string): string {
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

async function save() {
  if (busy.value || uploadState.value === 'failed' || !editTitle.value.trim()) return
  saving.value = true
  error.value = ''
  try {
    const attachments = editAttachments.value.map(({ id, visibility }) => ({ id, visibility }))
    if (isEditingExisting.value && detail.value) {
      detail.value = await postAdminApi.update(detail.value.id, {
        title: editTitle.value.trim(),
        body: editBody.value,
        sort_order: editSort.value,
        attachments: attachmentsChanged.value ? attachments : undefined,
        expected_updated_at: attachmentsChanged.value ? attachmentVersion.value : undefined,
      })
      resetAttachments(detail.value)
      notice.value = '已保存'
    } else {
      const created = await postAdminApi.create({
        title: editTitle.value.trim(),
        body: editBody.value,
        sort_order: editSort.value,
        slug: editSlug.value.trim() || undefined,
        attachments,
      })
      // 创建成功立即切换为编辑已有文章；后续公告设置失败也不能重复建文。
      activeId.value = created.id
      detail.value = created
      resetAttachments(created)
      editing.value = false
      // 勾了「发成公告」就顺手开弹窗——不用再去另一区块点一次
      if (createAsPopup.value) {
        await postAdminApi.setPopup(
          created.id,
          true,
          popupUntil.value ? new Date(popupUntil.value).toISOString() : undefined,
        )
        notice.value = '已发布并设为公告'
      } else {
        notice.value = '已创建'
      }
      activeId.value = created.id
      createAsPopup.value = false
      editing.value = false
    }
    await load()
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '保存失败'
  } finally {
    saving.value = false
  }
}

async function remove() {
  if (!detail.value || busy.value) return
  const id = detail.value.id
  if (!await confirmAction(`确定删除《${detail.value.title}》？`)) return
  if (busy.value || activeId.value !== id) return
  saving.value = true
  try {
    await postAdminApi.remove(id)
    detail.value = null
    activeId.value = null
    editing.value = false
    resetAttachments()
    notice.value = '已删除'
    await load()
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '删除失败'
  } finally { saving.value = false }
}

async function togglePopup(on: boolean) {
  if (!detail.value || busy.value) return
  togglingPopup.value = true
  error.value = ''
  try {
    await postAdminApi.setPopup(
      detail.value.id,
      on,
      on && popupUntil.value ? new Date(popupUntil.value).toISOString() : undefined,
    )
    notice.value = on ? '已设为公告' : '已取消公告'
    await load()
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '操作失败'
  } finally {
    togglingPopup.value = false
  }
}

async function togglePublish() {
  if (!detail.value || busy.value) return
  saving.value = true
  const next = !detail.value.published
  try {
    await postAdminApi.setPublished(detail.value.id, next)
    notice.value = next ? '已上架' : '已下架'
    await load()
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '操作失败'
  } finally { saving.value = false }
}

onMounted(async () => {
  window.addEventListener('beforeunload', beforeUnload)
  await ensureLoaded()
  await load()
})
onUnmounted(() => { disposed = true; ++requestId; window.removeEventListener('beforeunload', beforeUnload) })
</script>

<template>
  <div class="mx-auto w-full max-w-6xl space-y-4">
    <AdminWorkspaceNav active="posts"><RefreshButton :busy="loading || busy" @click="refresh" /></AdminWorkspaceNav>

    <ActionNotice :message="error" variant="error" />
    <ActionNotice :message="notice" />

    <div v-if="!loaded" class="flex items-center gap-2 py-10 text-sm text-muted-foreground">
      <Loader2 class="h-4 w-4 animate-spin" />
      正在读取…
    </div>

    <div v-else class="grid gap-4 lg:grid-cols-[260px_minmax(0,1fr)]">
      <!-- 手机端进入文章后只保留编辑区，避免列表和编辑器一起挤在窄屏里。 -->
      <Card class="min-w-0" :class="editing || activeId ? 'hidden lg:block' : ''">
        <div class="flex items-center justify-between gap-2 border-b border-border/40 px-3 py-2">
          <div class="flex min-w-0 items-center gap-2">
            <span class="shrink-0 text-xs font-medium text-muted-foreground">全部文章</span>
            <button
              class="shrink-0 rounded px-1.5 py-0.5 text-[11px] text-muted-foreground/80 transition-colors hover:bg-accent hover:text-foreground"
              :title="sortMode === 'front' ? '当前：前台顺序（排序值优先），点击切到按时间' : '当前：按时间，点击切回前台顺序'"
              @click="sortMode = sortMode === 'front' ? 'time' : 'front'"
            >
              {{ sortMode === 'front' ? '前台顺序' : '按时间' }}
            </button>
          </div>
          <Button size="sm" :disabled="busy" @click="startNew">
            <Plus class="h-3.5 w-3.5" />
            写新的
          </Button>
        </div>
        <CardContent class="p-1">
          <p v-if="!posts.length" class="px-3 py-6 text-center text-xs text-muted-foreground">
            还没有文章
          </p>
          <button
            v-for="post in sortedPosts"
            :key="post.id"
            type="button"
            :disabled="busy"
            class="row-action flex min-h-16 w-full items-center gap-2 rounded-md px-3 py-2 text-left"
            :class="activeId === post.id ? 'bg-accent' : ''"
            @click="select(post.id)"
          >
            <div class="min-w-0 flex-1">
              <p class="flex items-center gap-1.5 truncate text-sm font-medium">
                <Megaphone
                  v-if="post.is_popup"
                  class="h-3.5 w-3.5 shrink-0 text-amber-600 dark:text-amber-500"
                />
                {{ post.title }}
              </p>
              <p class="text-[11px] text-muted-foreground">
                <MemberName :name="post.author_name || '—'" :signature="post.author_signature" />
                <span v-if="!post.published"> · 已下架</span>
              </p>
            </div>
          </button>
        </CardContent>
      </Card>

      <!-- 右：编辑区 -->
      <div class="min-w-0 space-y-3" :class="editing || activeId ? '' : 'hidden lg:block'">
        <div v-if="detailLoading" class="flex items-center gap-2 py-16 text-sm text-muted-foreground">
          <Loader2 class="h-4 w-4 animate-spin" />
          正在读取文章…
        </div>
        <p
          v-else-if="!editing && !detail"
          class="py-16 text-center text-sm text-muted-foreground"
        >
          左边选一篇，或者点「写新的」
        </p>

        <Card v-if="editing || detail">
          <CardHeader class="pb-2">
            <div class="flex items-center justify-between gap-2">
              <Button
                variant="ghost"
                size="sm"
                class="-ml-2 shrink-0 px-2 lg:hidden"
                @click="backToList"
              >
                <ArrowLeft class="mr-1.5 h-4 w-4" />
                返回
              </Button>
              <CardTitle class="min-w-0 flex-1 text-sm font-medium">
                {{ isEditingExisting ? '编辑文章' : '新文章' }}
              </CardTitle>
              <div v-if="detail" class="flex shrink-0 items-center gap-1">
                <Button
                  variant="ghost"
                  size="sm"
                  :disabled="busy"
                  @click="togglePublish"
                >
                  <component :is="detail.published ? EyeOff : Eye" class="mr-1 h-3.5 w-3.5" />
                  {{ detail.published ? '下架' : '上架' }}
                </Button>
                <IconButton v-if="isAdmin" label="删除文章" destructive :disabled="busy" @click="remove"><Trash2 class="h-4 w-4" /></IconButton>
              </div>
            </div>
          </CardHeader>
          <CardContent class="space-y-3">
            <div class="grid gap-2 sm:grid-cols-[1fr_180px_100px]">
              <Input v-model="editTitle" aria-label="文章标题" placeholder="标题" :disabled="busy" />
              <Input
                v-model="editSlug"
                placeholder="slug（留空自动生成）"
                class="font-mono"
                :disabled="isEditingExisting || busy"
              />
              <Input
                v-model.number="editSort"
                type="number"
                placeholder="排序"
                :disabled="busy"
                title="大的排前面"
              />
            </div>

            <!-- 编辑器：v-if 保证每次新建/换文章都是全新实例 -->
            <PostEditor v-if="editing || detail" :key="activeId ?? 'new'" v-model="editBody" />
            <PostAttachmentsEditor
              v-if="!detail || isAdmin || detail.author_id === user?.id"
              :key="`attachments-${attachmentEditorKey}`"
              v-model="editAttachments"
              v-model:state="uploadState"
              :saved="savedAttachments"
              :disabled="saving || togglingPopup"
            />

            <!-- 新建时就能发成公告，不用先保存再找开关 -->
            <div
              v-if="!isEditingExisting && isAdmin"
              class="flex flex-wrap items-center gap-3 rounded-md border border-border/50 bg-muted/20 px-3 py-2"
            >
              <label class="flex cursor-pointer items-center gap-2 text-xs">
                <input
                  v-model="createAsPopup"
                  type="checkbox"
                  class="h-4 w-4 rounded border-input accent-primary"
                />
                <span class="flex items-center gap-1">
                  <Megaphone class="h-3.5 w-3.5" />
                  发布时设为公告
                </span>
              </label>
              <template v-if="createAsPopup">
                <label class="text-xs text-muted-foreground">自动下架</label>
                <Input v-model="popupUntil" type="datetime-local" class="w-auto" :disabled="busy" />
                <span class="text-[10px] text-muted-foreground/70">留空 = 手动关</span>
              </template>
            </div>

            <div class="flex items-center gap-2">
              <Button :disabled="busy || uploadState === 'failed' || !editTitle.trim() || (isEditingExisting && !dirty)" @click="save">
                <Loader2 v-if="saving" class="mr-1.5 h-3.5 w-3.5 animate-spin" />
                <Check v-else class="mr-1.5 h-3.5 w-3.5" />
                {{ isEditingExisting ? '保存' : '发布' }}
              </Button>
              <p v-if="uploadState === 'failed'" class="text-xs text-muted-foreground">
                请重试或移除上传失败的附件。
              </p>
              <p v-else-if="isEditingExisting" class="text-[11px] text-muted-foreground/70">
                改了内容会推高版本号，开着弹窗的话确认过的人也会再看到一次
              </p>
            </div>
          </CardContent>
        </Card>

        <!-- 公告开关：独立一块，只有管理员可见 -->
        <Card v-if="detail && isAdmin">
          <CardHeader class="pb-2">
            <CardTitle class="flex items-center gap-1.5 text-sm font-medium">
              <Megaphone class="h-4 w-4 text-muted-foreground" />
              公告弹窗
            </CardTitle>
          </CardHeader>
          <CardContent class="space-y-3">
            <p class="text-xs text-muted-foreground">
              开着的公告会在全站弹一次。同一时刻只弹一篇——开这篇会自动关掉别的。
            </p>
            <div class="flex flex-wrap items-center gap-2">
              <Button
                size="sm"
                :variant="detail.is_popup ? 'secondary' : 'default'"
                :disabled="busy"
                @click="togglePopup(!detail.is_popup)"
              >
                <Loader2 v-if="togglingPopup" class="mr-1.5 h-3.5 w-3.5 animate-spin" />
                {{ detail.is_popup ? '取消公告' : '设为公告' }}
              </Button>
              <template v-if="detail.is_popup">
                <label class="text-xs text-muted-foreground">自动下架</label>
                <Input
                  v-model="popupUntil"
                  type="datetime-local"
                  class="w-auto"
                  :disabled="busy"
                />
                <span class="text-[11px] text-muted-foreground/70">留空 = 手动关</span>
              </template>
            </div>
          </CardContent>
        </Card>

        <!-- 推送入口：点开弹窗选群体发通知 -->
        <Card v-if="detail && isAdmin">
          <CardHeader class="pb-2">
            <CardTitle class="flex items-center gap-1.5 text-sm font-medium">
              <Bell class="h-4 w-4 text-muted-foreground" />
              推送通知
            </CardTitle>
          </CardHeader>
          <CardContent class="space-y-3">
            <p class="text-xs text-muted-foreground">
              发到开了通知的设备上，页面关着也能收到。
            </p>
            <div class="flex items-center gap-2">
              <Button size="sm" variant="outline" :disabled="busy || !detail.published" @click="pushOpen = true">
                <Bell class="mr-1.5 h-3.5 w-3.5" />
                推送
              </Button>
              <span v-if="!detail.published" class="text-[11px] text-muted-foreground/70">先上架再推送。</span>
            </div>
          </CardContent>
        </Card>
        <PushDialog
          v-model:open="pushOpen"
          :initial-title="detail?.title ?? ''"
          :initial-url="detail ? `/post/${detail.slug}` : '/'"
        />
      </div>
    </div>
  </div>
</template>
