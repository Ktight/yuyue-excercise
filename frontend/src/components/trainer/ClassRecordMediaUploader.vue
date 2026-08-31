<script setup lang="ts">
import axios from 'axios'
import { computed, ref, watch } from 'vue'

import { classMediaApi, classRecordsApi } from '@/api/modules/training'
import { schedulesApi } from '@/api/modules/courses'
import { useAuthStore } from '@/stores/auth'

type UploadState = 'pending'|'uploading'|'success'|'failed'
type UploadItem = { key:number; file:File; state:UploadState; error:string; retryable:boolean; mediaType:'图片'|'视频'|'文件' }

const props = withDefaults(defineProps<{ recordId?:string; existingCount?:number; disabled?:boolean }>(), {
  recordId:'', existingCount:0, disabled:false,
})
const emit = defineEmits<{ uploaded:[]; 'dirty-change':[value:boolean] }>()
const auth=useAuthStore()
const items = ref<UploadItem[]>([])
let sequence = 0
const allowedTypes = new Map<string,'图片'|'视频'>([
  ['image/jpeg','图片'], ['image/png','图片'], ['image/webp','图片'],
  ['video/mp4','视频'], ['video/quicktime','视频'],
] as const)
const failedCount = computed(() => items.value.filter(item => item.state === 'failed').length)
const queueDirty = computed(() => items.value.some(item => item.state !== 'success'))
const writing = ref(false)
watch(queueDirty,value=>emit('dirty-change',value),{immediate:true})

function backendMessage(error:unknown) {
  if (!axios.isAxiosError(error)||!error.response) return '上传失败，请稍后重试'
  if(error.response.status===401)return'登录状态已失效，请重新登录'
  if(error.response.status===403)return'当前训练师无权上传这份档案的媒体'
  if(error.response.status===404)return'档案不存在或已不在当前训练师范围'
  if(error.response.status===409)return'档案状态已变化，请刷新后重试'
  if(error.response.status===413)return'文件超过当前允许的大小'
  if(error.response.status===503)return'媒体服务暂时不可用，请稍后重试'
  return '上传失败，请稍后重试'
}

function selectFiles(event:Event) {
  const input = event.target as HTMLInputElement
  const selected = Array.from(input.files ?? [])
  let remaining = Math.max(0, 20 - props.existingCount - items.value.filter(item => item.retryable || item.state === 'success').length)
  selected.forEach(file => {
    const mediaType = allowedTypes.get(file.type) ?? '文件'
    let error = '', retryable = true
    if (!allowedTypes.has(file.type)) { error = '仅支持 JPEG、PNG、WebP、MP4 或 QuickTime'; retryable = false }
    else if (file.size <= 0) { error = '文件不能为空'; retryable = false }
    else if (file.size > 10 * 1024 * 1024) { error = '单个文件不能超过 10 MiB'; retryable = false }
    else if (remaining <= 0) { error = '每份档案最多添加 20 个媒体文件'; retryable = false }
    else remaining--
    items.value.push({ key:++sequence, file, mediaType, state:error?'failed':'pending', error, retryable })
  })
  input.value = ''
}

function markPreflightFailure(message:string) {
  items.value.forEach(item=>{if(item.state==='pending'||(item.state==='failed'&&item.retryable)){item.state='failed';item.error=message}})
}
async function verifyWritable(recordId:string) {
  try {
    const record=await classRecordsApi.get(recordId)
    if(record.id!==recordId||record.trainer_id!==auth.user?.id){markPreflightFailure('档案归属已变化，无法上传');return false}
    const schedule=await schedulesApi.getDetail(record.schedule_id)
    if(schedule.id!==record.schedule_id||schedule.trainer_id!==auth.user?.id||!(schedule.status==='published'||schedule.status==='completed')){markPreflightFailure('场次已不可维护，无法上传');return false}
    return true
  } catch(error) { markPreflightFailure(backendMessage(error));return false }
}

async function upload(item:UploadItem, recordId:string) {
  if (auth.user?.role!=='trainer'||!item.retryable || item.state === 'success' || item.state === 'uploading') return
  item.state = 'uploading'; item.error = ''
  try {
    await classMediaApi.upload(recordId, item.file)
    item.state = 'success'
    emit('uploaded')
  } catch (error) {
    item.state = 'failed'; item.error = backendMessage(error)
  }
}

async function uploadAll(recordIdOverride?:string) {
  if(auth.user?.role!=='trainer'||writing.value)return{failed:items.value.filter(item=>item.state!=='success').length,uploaded:0}
  if(!items.value.some(item=>item.state==='pending'||(item.state==='failed'&&item.retryable)))return{failed:failedCount.value,uploaded:0}
  const recordId = recordIdOverride || props.recordId
  if (!recordId) return { failed:items.value.filter(item => item.state !== 'success').length, uploaded:0 }
  writing.value=true
  try {
    if(!await verifyWritable(recordId))return{failed:items.value.filter(item=>item.state!=='success').length,uploaded:0}
    const before = items.value.filter(item => item.state === 'success').length
    for (const item of items.value) {
      if (item.state === 'pending' || (item.state === 'failed' && item.retryable)) await upload(item, recordId)
    }
    const after = items.value.filter(item => item.state === 'success').length
    return { failed:failedCount.value, uploaded:after-before }
  } finally {
    writing.value=false
  }
}

async function retry(item:UploadItem) {
  if (!props.recordId||writing.value) return
  writing.value=true
  try {
    if(!await verifyWritable(props.recordId))return
    await upload(item, props.recordId)
  } finally { writing.value=false }
}

function removeQueued(item:UploadItem) {
  if (item.state === 'uploading' || item.state === 'success') return
  items.value = items.value.filter(candidate => candidate.key !== item.key)
}

function resetQueue() {
  if (!writing.value) items.value = []
}

defineExpose({ uploadAll, resetQueue, failedCount, queueDirty })
</script>

<template>
  <section class="media-uploader" aria-label="课时媒体上传">
    <label class="picker">选择图片或视频
      <input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4,video/quicktime" :disabled="disabled||writing" @change="selectFiles">
    </label>
    <p>JPEG、PNG、WebP、MP4、QuickTime；单个文件不超过 10 MiB，每份档案最多 20 个。</p>
    <div v-for="item in items" :key="item.key" class="upload-row" :data-upload-state="item.state">
      <div><strong>{{ item.mediaType }} · {{ item.file.name }}</strong><small>{{ (item.file.size / 1024 / 1024).toFixed(2) }} MiB</small><small v-if="item.error" class="error">{{ item.error }}</small></div>
      <span>{{ {pending:'待上传',uploading:'上传中',success:'已上传',failed:'上传失败'}[item.state] }}</span>
      <button v-if="item.state==='failed'&&item.retryable&&recordId" type="button" :disabled="disabled||writing" @click="retry(item)">重试</button>
      <button v-if="item.state==='pending'||(item.state==='failed'&&!item.retryable)" type="button" :disabled="disabled||writing" @click="removeQueued(item)">移除</button>
    </div>
  </section>
</template>

<style scoped>
.media-uploader{display:grid;gap:10px}.picker{display:inline-flex;align-items:center;justify-content:center;min-height:42px;border:1px dashed #9aaea0;border-radius:10px;background:#f7faf8;font-weight:700;cursor:pointer}.picker input{position:absolute;width:1px;height:1px;opacity:0}.media-uploader>p{margin:0;color:#6f7a73;font-size:13px}.upload-row{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:8px;align-items:center;padding:10px;border:1px solid #e2e8e4;border-radius:10px}.upload-row small{display:block;color:#758178}.upload-row .error{color:#a33f3f}.upload-row[data-upload-state="success"]>span{color:#25834f}.upload-row[data-upload-state="failed"]>span{color:#a33f3f}@media(max-width:560px){.upload-row{grid-template-columns:1fr auto}.upload-row button{grid-column:2}}
</style>
