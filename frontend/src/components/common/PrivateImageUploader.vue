<script setup lang="ts">
import axios from 'axios'
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { showToast } from 'vant'

import { mediaApi, type MediaPurpose } from '@/api/modules/media'

type UploadState = 'loading' | 'uploading' | 'available' | 'failed'
interface Entry {
  key: string
  reference?: string
  name: string
  preview: string
  state: UploadState
  error: string
  file?: File
  sessionUpload?: boolean
  bound?: boolean
  refreshTimer?: number
}

const props = withDefaults(defineProps<{
  modelValue: string[]
  purpose: MediaPurpose
  maxCount?: number
  companyId?: number
  disabled?: boolean
  discardUnboundOnUnmount?: boolean
}>(), { maxCount: 9, disabled: false, discardUnboundOnUnmount: true })
const emit = defineEmits<{
  'update:modelValue': [references: string[]]
  busy: [value: boolean]
  invalid: [value: boolean]
}>()
const entries = ref<Entry[]>([])
const busy = computed(() => entries.value.some((entry) => ['loading', 'uploading'].includes(entry.state)))
const invalid = computed(() => entries.value.some((entry) => entry.state === 'failed'))

watch(busy, (value) => emit('busy', value), { immediate: true })
watch(invalid, (value) => emit('invalid', value), { immediate: true })
watch(
  () => props.modelValue,
  async (references) => {
    const removed=entries.value.filter((entry)=>entry.reference&&!references.includes(entry.reference)&&entry.state!=='failed')
    for(const entry of removed)window.clearTimeout(entry.refreshTimer)
    entries.value = entries.value.filter(
      (entry) => !entry.reference || references.includes(entry.reference) || entry.state === 'failed',
    )
    for (const reference of references) {
      if (entries.value.some((entry) => entry.reference === reference)) continue
      const entry = reactive<Entry>({ key: reference, reference, name: '已绑定图片', preview: '', state: 'loading', error: '',bound:true })
      entries.value.push(entry)
      await resolvePreview(entry)
    }
  },
  { immediate: true },
)

function message(error: unknown) {
  if (axios.isAxiosError(error)) {
    if(!error.response)return '无法连接图片服务，请检查网络后重试'
    if(error.response.status===413)return '图片超过 10 MiB'
    if(error.response.status===503)return '图片服务暂时不可用，请稍后重试'
    if(error.response.status>=500)return '图片服务暂时不可用，请稍后重试'
    if(error.response.status===403)return '当前账号无权上传此图片'
    return '图片上传失败，请重试'
  }
  return '图片上传失败，请重试'
}

function scheduleRefresh(entry:Entry,expiresAt:string){window.clearTimeout(entry.refreshTimer);const delay=Math.min(2_147_483_647,Math.max(1_000,new Date(expiresAt).getTime()-Date.now()-15_000));entry.refreshTimer=window.setTimeout(()=>void resolvePreview(entry),delay)}
async function resolvePreview(entry:Entry){
  if(!entry.reference)return
  entry.state='loading';entry.error=''
  try{const access=await mediaApi.getAccess(entry.reference);entry.preview=access.thumbnail_access_url;entry.state='available';scheduleRefresh(entry,access.expires_at)}
  catch{entry.state='failed';entry.error='私有图片暂时无法显示，请重试'}
}

async function upload(entry: Entry) {
  if (!entry.file) return false
  entry.state = 'uploading'
  entry.error = ''
  try {
    const access = await mediaApi.uploadImage(entry.file, props.purpose, {
      companyId: props.companyId,
    })
    URL.revokeObjectURL(entry.preview)
    entry.reference = access.reference
    entry.key = access.reference
    entry.preview = access.thumbnail_access_url
    entry.state = 'available'
    entry.sessionUpload = true
    entry.bound = false
    entry.file = undefined
    scheduleRefresh(entry,access.expires_at)
    return true
  } catch (error) {
    entry.state = 'failed'
    entry.error = message(error)
    return false
  }
}

async function selected(event: Event) {
  const input = event.target as HTMLInputElement
  const selectedFiles = Array.from(input.files ?? [])
  input.value = ''
  const remaining = Math.max(0, props.maxCount - entries.value.length)
  const accepted = selectedFiles.slice(0, remaining)
  const rejectedCount = selectedFiles.length - accepted.length
  const tasks: Promise<boolean>[] = []
  let validationFailures = 0
  for (const file of accepted) {
    const entry = reactive<Entry>({
      key: `${file.name}-${file.lastModified}-${Math.random()}`,
      name: file.name,
      preview: URL.createObjectURL(file),
      state: 'uploading',
      error: '',
      file,
    })
    entries.value.push(entry)
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      entry.state = 'failed'
      entry.error = '仅支持 JPEG、PNG 或 WebP'
      validationFailures += 1
    } else if (file.size <= 0 || file.size > 10 * 1024 * 1024) {
      entry.state = 'failed'
      entry.error = '单张图片必须大于 0 且不超过 10 MiB'
      validationFailures += 1
    } else {
      tasks.push(upload(entry))
    }
  }
  const outcomes = await Promise.all(tasks)
  emit(
    'update:modelValue',
    entries.value.flatMap((entry) => entry.reference && entry.state === 'available' ? [entry.reference] : []),
  )
  const succeeded = outcomes.filter(Boolean).length
  const failed = outcomes.length - succeeded + validationFailures
  if (rejectedCount || failed) {
    showToast(`已上传 ${succeeded} 张，${failed + rejectedCount} 张未成功`)
  }
}

async function retry(entry: Entry) {
  if (await upload(entry)) {
    emit('update:modelValue', entries.value.flatMap((item) => item.reference && item.state === 'available' ? [item.reference] : []))
  }
}

async function remove(entry: Entry) {
  if (entry.reference && entry.sessionUpload) {
    try { await mediaApi.discard(entry.reference) } catch { /* It may already be bound after a save. */ }
  }
  if (entry.preview.startsWith('blob:')) URL.revokeObjectURL(entry.preview)
  window.clearTimeout(entry.refreshTimer)
  entries.value = entries.value.filter((item) => item !== entry)
  emit('update:modelValue', entries.value.flatMap((item) => item.reference && item.state === 'available' ? [item.reference] : []))
}

function markBound(references:string[]){for(const entry of entries.value){if(entry.reference&&references.includes(entry.reference)){entry.sessionUpload=false;entry.bound=true}}}
function managedReferences(){return entries.value.flatMap(entry=>entry.reference&&(entry.bound||entry.state==='available')?[entry.reference]:[])}
defineExpose({markBound,managedReferences})

onBeforeUnmount(() => {
  for (const entry of entries.value) {
    if (props.discardUnboundOnUnmount && entry.reference && entry.sessionUpload) void mediaApi.discard(entry.reference).catch(() => undefined)
    window.clearTimeout(entry.refreshTimer)
    if (entry.preview.startsWith('blob:')) URL.revokeObjectURL(entry.preview)
  }
})
</script>

<template>
  <div class="private-uploader">
    <div class="media-grid" aria-live="polite">
      <article v-for="entry in entries" :key="entry.key" class="media-item">
        <img v-if="entry.preview" :src="entry.preview" :alt="entry.name" @error="resolvePreview(entry)">
        <div v-else class="preview-placeholder">{{ entry.state === 'loading' ? '加载中' : '无预览' }}</div>
        <small :class="entry.state">{{ entry.state === 'available' ? '已上传' : entry.state === 'failed' ? entry.error : '上传中…' }}</small>
        <button v-if="entry.state === 'failed' && entry.file" class="secondary" type="button" @click="retry(entry)">重试</button><button v-else-if="entry.state==='failed'&&entry.reference" class="secondary" type="button" @click="resolvePreview(entry)">重新加载</button>
        <button class="danger secondary" type="button" :disabled="disabled || entry.state === 'uploading'" @click="remove(entry)">移除</button>
      </article>
    </div>
    <label v-if="entries.length < maxCount" class="picker" :class="{ disabled }">
      <input type="file" accept="image/jpeg,image/png,image/webp" :multiple="maxCount > 1" :disabled="disabled" @change="selected">
      <span>选择图片（{{ entries.length }}/{{ maxCount }}）</span>
      <small>JPEG / PNG / WebP，单张不超过 10 MiB</small>
    </label>
  </div>
</template>

<style scoped>
.media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 10px; margin-bottom: 10px; }
.media-item { display:grid; gap:6px; padding:8px; border:1px solid var(--color-border); border-radius:12px; background:#fff; }
.media-item img, .preview-placeholder { width:100%; aspect-ratio:1; object-fit:cover; border-radius:8px; background:var(--color-primary-lighter); }
.preview-placeholder { display:grid; place-items:center; color:var(--color-text-secondary); }
.failed { color: #b33b2e; }
.available { color: #287748; }
.picker { min-height:74px; display:grid; place-items:center; gap:4px; padding:16px; border:1px dashed var(--color-primary); border-radius:12px; color:var(--color-primary); background:var(--color-primary-lighter); cursor:pointer; }
.picker input { position: absolute; width: 1px; height: 1px; opacity: 0; }
.picker.disabled { opacity: .55; cursor: not-allowed; }
</style>
