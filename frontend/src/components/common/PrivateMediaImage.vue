<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'

import { mediaApi, type MediaPurpose } from '@/api/modules/media'

const props = withDefaults(defineProps<{ reference: string; alt?: string; thumbnail?: boolean; expectedPurpose?: MediaPurpose }>(), {
  alt: '',
  thumbnail: true,
})
const source = ref(''), failed = ref(false), loading = ref(false)
let refreshTimer: number | undefined
let generation = 0

function safeUrl(value:string){
  try { const parsed=new URL(value,window.location.origin);return ['http:','https:'].includes(parsed.protocol) }
  catch { return false }
}

async function resolve() {
  const requestGeneration=++generation,reference=props.reference,thumbnail=props.thumbnail
  source.value = ''
  failed.value = false
  if (!props.reference) return
  loading.value = true
  try {
    const access = await mediaApi.getAccess(reference)
    if(requestGeneration!==generation||reference!==props.reference)return
    const expiresAt=new Date(access.expires_at).getTime(),ttl=expiresAt-Date.now(),url=thumbnail?access.thumbnail_access_url:access.access_url
    const imageType=['image/jpeg','image/png','image/webp'].includes(access.content_type)
    const strictAccess=!props.expectedPurpose||(access.reference===reference&&access.state==='available'&&access.purpose===props.expectedPurpose&&imageType&&Number.isInteger(access.file_size)&&access.file_size>0&&access.file_size<=10*1024*1024&&ttl>15_000&&ttl<=5*60_000+5_000&&safeUrl(url))
    if(!strictAccess)throw new Error('invalid media access')
    source.value = url
    window.clearTimeout(refreshTimer)
    const refreshIn = Math.min(2_147_000_000,Math.max(1_000, expiresAt - Date.now() - 15_000))
    refreshTimer = window.setTimeout(resolve, refreshIn)
  } catch {
    if(requestGeneration===generation)failed.value = true
  } finally {
    if(requestGeneration===generation)loading.value = false
  }
}

watch(() => [props.reference, props.thumbnail, props.expectedPurpose], resolve, { immediate: true })
onBeforeUnmount(() => { generation++;window.clearTimeout(refreshTimer) })
</script>

<template>
  <span class="private-image">
    <span v-if="loading" class="placeholder">加载中</span>
    <button v-else-if="failed || !source" class="placeholder retry" type="button" @click="resolve">图片不可用，点击重试</button>
    <img v-else :src="source" :alt="alt" @error="resolve">
  </span>
</template>

<style scoped>
.private-image, .private-image img, .placeholder { display: block; width: 100%; height: 100%; }
.private-image img { object-fit: cover; }
.placeholder { display:grid; place-items:center; min-height:72px; border:0; border-radius:0; background:var(--color-primary-lighter); color:var(--color-text-secondary); font-size:12px; }
.retry { width:100%; }
</style>
