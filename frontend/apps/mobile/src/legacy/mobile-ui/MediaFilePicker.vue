<script setup lang="ts">
/* global Event, File, HTMLInputElement, URL */
import { PhImage, PhPlayCircle, PhUploadSimple, PhVideoCamera, PhX } from '@phosphor-icons/vue';
import { computed, ref } from 'vue';

export interface MediaFileItem {
  id: string;
  name: string;
  kind: 'image' | 'video';
  src: string;
  file?: File;
}

const props = withDefaults(
  defineProps<{
    title?: string;
    description?: string;
    modelValue?: MediaFileItem[];
    maxFiles?: number;
  }>(),
  {
    title: '图片与视频',
    description: '选择需要上传的媒体文件',
    modelValue: undefined,
    maxFiles: 9,
  },
);

const emit = defineEmits<{
  change: [items: MediaFileItem[]];
  'update:modelValue': [items: MediaFileItem[]];
}>();
const localItems = ref<MediaFileItem[]>([]);
const items = computed(() => props.modelValue ?? localItems.value);
const error = ref('');
const objectUrls = new Set<string>();

function commit(next: MediaFileItem[]) {
  if (props.modelValue === undefined) localItems.value = next;
  emit('update:modelValue', next);
  emit('change', next);
}

function addFiles(event: Event) {
  const input = event.target as HTMLInputElement;
  const incoming = Array.from(input.files ?? []);
  const available = Math.max(0, props.maxFiles - items.value.length);
  const accepted: MediaFileItem[] = [];
  let nextError = '';

  incoming.slice(0, available).forEach((file) => {
    const isImage = file.type.startsWith('image/');
    const isVideo = file.type.startsWith('video/');
    if ((!isImage && !isVideo) || file.size > 10 * 1024 * 1024) {
      nextError = '仅支持图片或视频，单个文件不得超过 10MB。';
      return;
    }
    const src = URL.createObjectURL(file);
    objectUrls.add(src);
    accepted.push({
      id: `${file.name}-${file.lastModified}-${file.size}`,
      name: file.name,
      kind: isVideo ? 'video' : 'image',
      src,
      file,
    });
  });
  if (incoming.length > available) nextError = `最多选择 ${props.maxFiles} 个文件。`;
  commit([...items.value, ...accepted]);
  error.value = nextError;
  input.value = '';
}

function remove(id: string) {
  const target = items.value.find((item) => item.id === id);
  if (target && objectUrls.has(target.src)) {
    URL.revokeObjectURL(target.src);
    objectUrls.delete(target.src);
  }
  commit(items.value.filter((item) => item.id !== id));
  error.value = '';
}
</script>

<template>
  <section class="record-media">
    <div class="record-media-heading">
      <div>
        <strong>{{ title }}</strong
        ><span>{{ description }}</span>
      </div>
      <small>{{ items.length }}/{{ maxFiles }}</small>
    </div>
    <div v-if="items.length" class="media-preview-grid">
      <article v-for="item in items" :key="item.id">
        <template v-if="item.kind === 'video'">
          <video :src="item.src" muted preload="metadata" />
          <PhPlayCircle class="media-kind-icon" :size="25" weight="fill" />
        </template>
        <img v-else :src="item.src" :alt="item.name" />
        <button type="button" :aria-label="`移除${item.name}`" @click="remove(item.id)">
          <PhX :size="14" weight="bold" />
        </button>
      </article>
    </div>
    <div v-else class="media-empty">
      <PhUploadSimple :size="27" /><span>尚未选择图片或视频</span>
    </div>
    <div class="media-upload-actions">
      <label>
        <PhImage :size="18" />添加图片
        <input type="file" accept="image/*" multiple @change="addFiles" />
      </label>
      <label>
        <PhVideoCamera :size="18" />添加视频
        <input type="file" accept="video/*" multiple @change="addFiles" />
      </label>
    </div>
    <p class="media-upload-note">最多 {{ maxFiles }} 个文件，单个文件不得超过 10MB。</p>
    <p v-if="error" class="media-upload-error" role="alert">{{ error }}</p>
  </section>
</template>
