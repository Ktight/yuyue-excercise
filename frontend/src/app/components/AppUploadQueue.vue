<script setup lang="ts">
import AppMediaPreview from './AppMediaPreview.vue';
import type { AppUploadQueueItem } from './upload.types';

defineProps<{ items: AppUploadQueueItem[]; formatSize: (bytes: number) => string }>();
defineEmits<{ remove: [string]; retry: [string] }>();

const statusText: Record<AppUploadQueueItem['status'], string> = {
  queued: '等待上传',
  uploading: '上传中…',
  attached: '已上传',
  failed: '上传失败',
};
</script>

<template>
  <section v-if="items.length" class="upload-queue" aria-label="上传队列">
    <header>
      <strong>上传队列</strong>
      <small>{{ items.length }} 个文件</small>
    </header>
    <article v-for="item in items" :key="item.id">
      <AppMediaPreview
        :kind="item.kind"
        :src="item.previewUrl"
        :alt="item.file.name"
        :controls="false"
      />
      <div class="upload-queue__meta">
        <strong :title="item.file.name">{{ item.file.name }}</strong>
        <small>{{ formatSize(item.file.size) }} · {{ statusText[item.status] }}</small>
        <p v-if="item.error" role="alert">{{ item.error }}</p>
      </div>
      <button
        v-if="item.status === 'failed'"
        type="button"
        class="upload-queue__retry"
        @click="$emit('retry', item.id)"
      >
        重试
      </button>
      <button
        v-if="item.status !== 'uploading'"
        type="button"
        class="upload-queue__remove"
        :aria-label="`移除 ${item.file.name}`"
        @click="$emit('remove', item.id)"
      >
        ×
      </button>
      <span v-if="item.status === 'uploading'" class="upload-queue__progress" />
    </article>
  </section>
</template>

<style scoped>
.upload-queue {
  display: grid;
  gap: var(--space-2);
}
.upload-queue > header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
article {
  position: relative;
  display: grid;
  grid-template-columns: 56px minmax(0, 1fr) auto auto;
  gap: var(--space-3);
  align-items: center;
  min-height: 72px;
  padding: var(--space-2) var(--space-3);
  overflow: hidden;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-control);
}
article :deep(.media-preview) {
  width: 56px;
  height: 56px;
  border-radius: calc(var(--radius-control) - 2px);
}
.upload-queue__meta {
  min-width: 0;
}
.upload-queue__meta strong,
.upload-queue__meta small {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.upload-queue__meta small {
  margin-top: var(--space-1);
  color: var(--color-text-muted);
}
.upload-queue__meta p {
  margin: var(--space-1) 0 0;
  color: var(--color-danger);
  font-size: 0.875rem;
}
button {
  min-width: 38px;
  min-height: 38px;
}
.upload-queue__retry {
  color: var(--color-primary);
}
.upload-queue__remove {
  font-size: 1.25rem;
}
.upload-queue__progress {
  position: absolute;
  right: 0;
  bottom: 0;
  left: 0;
  height: 3px;
  background: linear-gradient(90deg, transparent, var(--color-primary), transparent);
  animation: uploading 1.2s linear infinite;
}
@keyframes uploading {
  from {
    transform: translateX(-100%);
  }
  to {
    transform: translateX(100%);
  }
}
</style>
