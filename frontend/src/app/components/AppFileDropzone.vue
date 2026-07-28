<script setup lang="ts">
import { ref } from 'vue';

withDefaults(
  defineProps<{
    accept?: string;
    disabled?: boolean;
    multiple?: boolean;
    title?: string;
    hint?: string;
  }>(),
  {
    accept: undefined,
    disabled: false,
    multiple: true,
    title: '添加文件',
    hint: '点击选择，或把文件拖到这里',
  },
);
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
    class="file-dropzone"
    :class="{ 'file-dropzone--dragging': dragging, 'file-dropzone--disabled': disabled }"
    @dragenter.prevent="dragging = true"
    @dragover.prevent="dragging = true"
    @dragleave.prevent="dragging = false"
    @drop.prevent="drop"
  >
    <span class="file-dropzone__icon" aria-hidden="true">＋</span>
    <strong>{{ title }}</strong>
    <span>{{ hint }}</span>
    <small><slot name="rules" /></small>
    <input
      :accept="accept"
      type="file"
      :multiple="multiple"
      :disabled="disabled"
      @change="change"
    />
  </label>
</template>

<style scoped>
.file-dropzone {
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
.file-dropzone:hover,
.file-dropzone--dragging {
  color: var(--color-text);
  background: color-mix(in srgb, var(--color-primary) 8%, white);
  border-color: var(--color-primary);
  transform: translateY(-1px);
}
.file-dropzone--disabled {
  cursor: not-allowed;
  opacity: 0.6;
}
.file-dropzone__icon {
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
.file-dropzone strong {
  color: var(--color-text);
}
.file-dropzone input {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
}
</style>
