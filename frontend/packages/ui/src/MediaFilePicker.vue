<script setup lang="ts">
import { PhImage, PhPlayCircle, PhVideoCamera, PhX } from '@phosphor-icons/vue';
import { computed, ref } from 'vue';
export interface MediaFileItem { id: string; name: string; kind: 'image' | 'video'; src: string; file?: File }
const props = withDefaults(defineProps<{ modelValue?: MediaFileItem[]; maxFiles?: number }>(), { modelValue: undefined, maxFiles: 9 });
const emit = defineEmits<{ 'update:modelValue': [items: MediaFileItem[]] }>();
const localItems = ref<MediaFileItem[]>([]); const items = computed(() => props.modelValue ?? localItems.value); const error = ref('');
function commit(next: MediaFileItem[]) { if (props.modelValue === undefined) localItems.value = next; emit('update:modelValue', next); }
function addFiles(event: Event) { const input = event.target as HTMLInputElement; const available = props.maxFiles - items.value.length; const accepted: MediaFileItem[] = []; error.value = ''; Array.from(input.files ?? []).slice(0, available).forEach((file) => { const image = file.type.startsWith('image/'); const video = file.type.startsWith('video/'); if (!image && !video) { error.value = '只能选择图片或视频'; return; } accepted.push({ id: `${file.name}-${file.lastModified}-${file.size}`, name: file.name, kind: video ? 'video' : 'image', src: URL.createObjectURL(file), file }); }); commit([...items.value, ...accepted]); input.value = ''; }
function remove(id: string) { commit(items.value.filter((item) => item.id !== id)); }
</script>

<template>
  <section class="record-media">
    <div class="record-media-heading"><div><strong>图片与视频</strong><span>这些文件归属于当前训练记录</span></div><small>{{ items.length }}/{{ maxFiles }}</small></div>
    <div v-if="items.length" class="media-preview-grid"><article v-for="item in items" :key="item.id"><video v-if="item.kind === 'video'" :src="item.src" muted /><img v-else :src="item.src" :alt="item.name" /><PhPlayCircle v-if="item.kind === 'video'" class="media-kind-icon" :size="25" weight="fill" /><button type="button" :aria-label="`移除${item.name}`" @click="remove(item.id)"><PhX :size="14" /></button></article></div>
    <div class="media-upload-actions"><label><PhImage :size="18" />添加图片<input type="file" accept="image/*" multiple @change="addFiles" /></label><label><PhVideoCamera :size="18" />添加视频<input type="file" accept="video/*" multiple @change="addFiles" /></label></div>
    <p v-if="error" class="media-upload-error" role="alert">{{ error }}</p>
  </section>
</template>
