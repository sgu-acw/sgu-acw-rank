<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'
import { Paperclip, Plus, X } from 'lucide-vue-next'
import ActionNotice from './ui/ActionNotice.vue'
import { Button } from './ui/button'
import IconButton from './ui/IconButton.vue'
import {
  ApiError,
  formatAttachmentSize,
  POST_ATTACHMENT_MAX_BYTES,
  POST_ATTACHMENT_MAX_FILES,
  POST_ATTACHMENT_TYPES,
  postAdminApi,
  type PostAttachment,
} from '../lib/api'

type BrowserFile = InstanceType<typeof window.File>
interface Job {
  key: number
  file: BrowserFile
  replaces: string | null
  progress: number | null
  error: string
}

const props = defineProps<{ disabled: boolean; saved: PostAttachment[] }>()
const attachments = defineModel<PostAttachment[]>({ required: true })
const state = defineModel<'idle' | 'uploading' | 'failed'>('state', { required: true })
const input = ref<HTMLInputElement | null>(null)
const target = ref<string | null>(null)
const jobs = ref<Job[]>([])
const notice = ref('')
const blocked = computed(() => props.disabled || state.value === 'uploading')
const occupied = computed(() => attachments.value.length + jobs.value.filter(job => !job.replaces).length)
let serial = 0
let uploadController: AbortController | null = null
let disposed = false

function choose(replaces: string | null = null) {
  if (blocked.value || (!replaces && occupied.value >= POST_ATTACHMENT_MAX_FILES)) return
  target.value = replaces
  if (input.value) {
    input.value.multiple = !replaces
    input.value.click()
  }
}

function inputChanged() {
  const files = Array.from(input.value?.files ?? [])
  if (input.value) input.value.value = ''
  enqueue(files, target.value)
}

function dropped(event: { dataTransfer: { files: ArrayLike<BrowserFile> } | null }) {
  enqueue(Array.from(event.dataTransfer?.files ?? []), null)
}

function enqueue(files: BrowserFile[], replaces: string | null) {
  if (blocked.value || files.length === 0) return
  const limit = replaces ? 1 : POST_ATTACHMENT_MAX_FILES - occupied.value
  if (files.length > limit) {
    notice.value = replaces ? '每次只能选择一个替换文件' : '每篇文章最多添加 5 个附件'
    return
  }
  notice.value = ''
  for (const file of files) {
    jobs.value.push({ key: ++serial, file, replaces, progress: null, error: '' })
  }
  void uploadQueue()
}

function forgetStaged(id: string) {
  if (!props.saved.some(file => file.id === id)) {
    // If the discard request fails, the server still expires the temporary upload.
    void postAdminApi.discardAttachment(id).catch(() => {})
  }
}

async function uploadQueue() {
  if (blocked.value || uploadController) return
  state.value = 'uploading'
  try {
    for (const job of jobs.value.filter(item => !item.error)) {
      const controller = new AbortController()
      uploadController = controller
      job.progress = 0
      try {
        if (!job.file.size) throw new ApiError(422, '附件内容为空')
        if (job.file.size > POST_ATTACHMENT_MAX_BYTES) throw new ApiError(413, '单个附件最多 10 MB')
        const result = await postAdminApi.uploadAttachment(job.file, (percent) => {
          job.progress = percent
        }, controller.signal)
        if (disposed) return
        const previous = attachments.value.find(file => file.id === job.replaces)
        attachments.value = previous
          ? attachments.value.map(file => file.id === previous.id
            ? { ...result, visibility: previous.visibility } : file)
          : [...attachments.value, result]
        jobs.value = jobs.value.filter(item => item.key !== job.key)
        if (previous) forgetStaged(previous.id)
      } catch (err) {
        if (disposed) return
        job.error = err instanceof ApiError ? err.message : '上传失败，请重试'
        job.progress = null
      }
    }
  } finally {
    uploadController = null
    if (!disposed) state.value = jobs.value.length ? 'failed' : 'idle'
  }
}

function retry(job: Job) {
  if (blocked.value) return
  job.error = ''
  void uploadQueue()
}

function removePending(job: Job) {
  if (blocked.value) return
  jobs.value = jobs.value.filter(item => item.key !== job.key)
  state.value = jobs.value.length ? 'failed' : 'idle'
}

function removeFile(id: string) {
  if (blocked.value) return
  attachments.value = attachments.value.filter(file => file.id !== id)
  jobs.value = jobs.value.filter(job => job.replaces !== id)
  state.value = jobs.value.length ? 'failed' : 'idle'
  notice.value = ''
  forgetStaged(id)
}

function changeVisibility(id: string, event: Event) {
  if (blocked.value) return
  const visibility = (event.target as HTMLSelectElement).value === 'public' ? 'public' : 'campus'
  attachments.value = attachments.value.map(file => file.id === id ? { ...file, visibility } : file)
}

onUnmounted(() => {
  disposed = true
  uploadController?.abort()
})
</script>

<template>
  <section class="min-w-0 rounded-lg border border-border/70" aria-labelledby="post-attachments-title"
    @dragover.prevent @drop.prevent="dropped">
    <div class="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
      <h3 id="post-attachments-title" class="flex items-center gap-2 text-sm font-medium">
        <Paperclip class="h-4 w-4 text-muted-foreground" aria-hidden="true" /> 附件
      </h3>
      <input ref="input" type="file" class="hidden" aria-label="选择附件文件"
        :accept="POST_ATTACHMENT_TYPES" @change="inputChanged" />
      <Button variant="outline" :disabled="blocked || occupied >= POST_ATTACHMENT_MAX_FILES" @click="choose()">
        <Plus class="mr-1.5 h-4 w-4" aria-hidden="true" /> 添加附件
      </Button>
    </div>
    <p class="px-3 pb-3 text-xs text-muted-foreground">可拖入 PDF、图片、XLSX、CSV 或 DOCX，最多 5 个，每个 10 MB。</p>

    <ul v-if="attachments.length || jobs.length" class="divide-y divide-border/50 border-t border-border/50">
      <li v-for="file in attachments" :key="file.id"
        class="flex min-w-0 flex-wrap items-center justify-between gap-x-3 gap-y-1 px-3 py-2">
        <div class="min-w-0 flex-auto">
          <p class="break-all text-sm font-medium">{{ file.filename }}</p>
          <p class="text-xs tabular-nums text-muted-foreground">{{ formatAttachmentSize(file.size) }}</p>
        </div>
        <div class="flex min-w-0 flex-wrap items-center gap-1">
          <select class="form-select w-auto max-w-full text-sm" :value="file.visibility" :disabled="blocked"
            :aria-label="`${file.filename} 的可见范围`" @change="changeVisibility(file.id, $event)">
            <option value="campus">仅校内成员</option>
            <option value="public">公开</option>
          </select>
          <Button variant="ghost" :aria-label="`更换 ${file.filename}`"
            :disabled="blocked || jobs.some(job => job.replaces === file.id)" @click="choose(file.id)">
            更换
          </Button>
          <IconButton destructive :label="`移除 ${file.filename}`" :disabled="blocked" @click="removeFile(file.id)">
            <X class="h-4 w-4" />
          </IconButton>
        </div>
      </li>
      <li v-for="job in jobs" :key="job.key" class="space-y-2 px-3 py-2">
        <div class="flex min-w-0 flex-wrap items-center justify-between gap-2">
          <div class="min-w-0">
            <p class="break-all text-sm font-medium">{{ job.file.name }}</p>
            <p v-if="!job.error" class="text-xs tabular-nums text-muted-foreground">
              {{ job.progress === null ? '等待上传' : job.progress === 100 ? '正在保存…' : `正在上传 ${job.progress}%` }}
            </p>
          </div>
          <div v-if="job.error" class="flex gap-1">
            <Button variant="outline" :disabled="blocked" @click="retry(job)">重试</Button>
            <IconButton destructive :label="`移除待上传文件 ${job.file.name}`" :disabled="blocked" @click="removePending(job)">
              <X class="h-4 w-4" />
            </IconButton>
          </div>
        </div>
        <progress v-if="job.progress !== null" :value="job.progress" max="100" class="block h-1.5 w-full accent-primary"
          :aria-label="`上传 ${job.file.name}`" />
        <ActionNotice :message="job.error" variant="error" />
      </li>
    </ul>
    <div v-if="notice" class="px-3 pb-3"><ActionNotice :message="notice" variant="info" /></div>
  </section>
</template>
