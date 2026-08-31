<script setup lang="ts">
withDefaults(defineProps<{ maxCount?: number; disabled?: boolean }>(), { maxCount: 9, disabled: false })
const emit = defineEmits<{ select: [files: File[]] }>()

function selected(event: Event) {
  const input = event.target as HTMLInputElement
  emit('select', Array.from(input.files ?? []))
  input.value = ''
}
</script>

<template>
  <label class="uploader" :class="{ disabled }">
    <input type="file" accept="image/*" multiple :disabled="disabled" @change="selected">
    <van-icon name="photograph" size="28" />
    <span>选择图片（最多 {{ maxCount }} 张）</span>
  </label>
</template>

<style scoped>
.uploader { display: grid; place-items: center; gap: 8px; min-height: 120px; padding: 20px; border: 1px dashed #9bab9f; border-radius: 16px; color: #4f655a; cursor: pointer; }
.uploader input { position: absolute; width: 1px; height: 1px; opacity: 0; }
.uploader.disabled { cursor: not-allowed; opacity: .55; }
</style>
