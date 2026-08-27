<script setup lang="ts">
import type { CourseMedia, TrainingMedia } from '@newyoga/api-client'

withDefaults(defineProps<{
  items: Array<CourseMedia | TrainingMedia>
  emptyText?: string
}>(), {
  emptyText: '尚未上传图片或视频',
})
</script>

<template>
  <div v-if="items.length" class="record-media-grid">
    <a
      v-for="media in items"
      :key="media.id"
      :href="media.access_url"
      target="_blank"
      rel="noreferrer"
    >
      <img
        v-if="media.media_type === 'image'"
        :src="media.access_url"
        :alt="media.original_filename"
      />
      <video v-else :src="media.access_url" muted preload="metadata"></video>
      <span>
        {{ media.original_filename }}
        <small>
          {{ (media.file_size / 1024 / 1024).toFixed(1) }} MB ·
          {{ media.media_type === 'image' ? '图片' : '视频' }}
        </small>
      </span>
    </a>
  </div>
  <p v-else class="media-empty">{{ emptyText }}</p>
</template>
