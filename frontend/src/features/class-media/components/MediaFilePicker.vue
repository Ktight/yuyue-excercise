<script setup lang="ts">
import { ref } from 'vue';
import { CLASS_MEDIA_ACCEPT } from '@/features/class-media/model';

withDefaults(defineProps<{ disabled?: boolean }>(), { disabled: false });
const emit = defineEmits<{ select: [globalThis.File[]] }>();
const dragging = ref(false);

function publish(files: globalThis.FileList | null) {
  const selected = Array.from(files ?? []);
  if (selected.length) emit('select', selected);
}

function change(event: globalThis.Event) {
  const input = event.target as globalThis.HTMLInputElement;
  publish(input.files);
  input.value = '';
}

function drop(event: globalThis.DragEvent) {
  dragging.value = false;
  publish(event.dataTransfer?.files ?? null);
}
</script>

<template>
  <label
    class="media-picker"
    :class="{ 'media-picker--dragging': dragging, 'media-picker--disabled': disabled }"
    @dragenter.prevent="dragging = true"
    @dragover.prevent="dragging = true"
    @dragleave.prevent="dragging = false"
    @drop.prevent="drop"
  >
    <span class="media-picker__icon" aria-hidden="true">＋</span>
    <strong>添加图片或视频</strong>
    <span>点击选择，或把文件拖到这里</span>
    <small>JPG、PNG、WebP、MP4、WebM，单个文件不超过 10MB</small>
    <input
      :accept="CLASS_MEDIA_ACCEPT"
      type="file"
      multiple
      :disabled="disabled"
      @change="change"
    />
  </label>
</template>

<style scoped>
.media-picker {
  display: grid;
  min-height: 152px;
  place-items: center;
  align-content: center;
  gap: var(--space-2);
  padding: var(--space-5);
  color: var(--color-text-muted);
  text-align: center;
  cursor: pointer;
  background: color-mix(in srgb, var(--color-primary) 3%, white);
  border: 1px dashed color-mix(in srgb, var(--color-primary) 45%, var(--color-border));
  border-radius: var(--radius-card);
  transition:
    background 160ms ease,
    border-color 160ms ease,
    transform 160ms ease;
}
.media-picker:hover,
.media-picker--dragging {
  color: var(--color-text);
  background: color-mix(in srgb, var(--color-primary) 8%, white);
  border-color: var(--color-primary);
  transform: translateY(-1px);
}
.media-picker--disabled {
  cursor: not-allowed;
  opacity: 0.6;
}
.media-picker__icon {
  display: grid;
  width: 42px;
  height: 42px;
  color: var(--color-primary);
  background: white;
  border: 1px solid var(--color-border);
  border-radius: 50%;
  place-items: center;
  font-size: 1.5rem;
}
.media-picker strong {
  color: var(--color-text);
}
.media-picker input {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
}
</style>
