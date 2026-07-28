<script setup lang="ts">
import ClassMediaCard from './ClassMediaCard.vue';
import type { ClassMedia, ClassMediaUpdateInput } from '@/features/class-media/model';

withDefaults(defineProps<{ items: ClassMedia[]; readonly?: boolean; busy?: boolean }>(), {
  readonly: false,
  busy: false,
});
defineEmits<{ save: [number, ClassMediaUpdateInput]; remove: [number] }>();
</script>

<template>
  <div v-if="items.length" class="media-gallery">
    <ClassMediaCard
      v-for="item in items"
      :key="item.id"
      :item="item"
      :readonly="readonly"
      :busy="busy"
      @save="(id, value) => $emit('save', id, value)"
      @remove="$emit('remove', $event)"
    />
  </div>
  <div v-else class="media-gallery__empty">
    <strong>还没有课堂图片或视频</strong>
    <p>{{ readonly ? '教练尚未上传课堂媒体。' : '上传体式照片或课堂短视频，方便课后复盘。' }}</p>
  </div>
</template>

<style scoped>
.media-gallery {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: var(--space-4);
}
.media-gallery__empty {
  padding: var(--space-6);
  color: var(--color-text-muted);
  text-align: center;
  background: color-mix(in srgb, var(--color-border) 24%, transparent);
  border-radius: var(--radius-card);
}
.media-gallery__empty p {
  margin-bottom: 0;
}
</style>
