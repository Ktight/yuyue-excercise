<script setup lang="ts">
import type { AppMediaKind } from './upload.types';

withDefaults(
  defineProps<{
    kind: AppMediaKind;
    src: string;
    thumbnail?: string;
    alt?: string;
    controls?: boolean;
  }>(),
  { thumbnail: '', alt: '', controls: true },
);
</script>

<template>
  <img v-if="kind === 'image'" class="media-preview" :src="thumbnail || src" :alt="alt" />
  <video
    v-else
    class="media-preview"
    :src="src"
    :poster="thumbnail || undefined"
    :controls="controls"
    :muted="!controls"
    preload="metadata"
  >
    当前浏览器不支持视频播放。
  </video>
</template>

<style scoped>
.media-preview {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  background: #171717;
}
</style>
