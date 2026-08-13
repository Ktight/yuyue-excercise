<script setup lang="ts">
/* global Event, FileReader, HTMLInputElement */
import { PhCamera, PhImage } from '@phosphor-icons/vue';
import { ref } from 'vue';

defineProps<{ previewUrl: string }>();
const emit = defineEmits<{ change: [dataUrl: string] }>();
const error = ref('');

function selectAvatar(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = '';
  if (!file) return;
  if (!file.type.startsWith('image/')) {
    error.value = '请选择图片文件。';
    return;
  }
  if (file.size > 1.5 * 1024 * 1024) {
    error.value = '头像图片不能超过 1.5MB。';
    return;
  }
  const reader = new FileReader();
  reader.addEventListener('load', () => {
    if (typeof reader.result !== 'string') return;
    error.value = '';
    emit('change', reader.result);
  });
  reader.readAsDataURL(file);
}
</script>

<template>
  <div class="avatar-file-picker">
    <img :src="previewUrl" alt="头像预览" />
    <div>
      <strong><PhImage :size="17" />头像图片</strong>
      <span>从手机相册或本机文件中选择，不需要填写网络地址。</span>
      <label>
        <PhCamera :size="17" />选择头像
        <input type="file" accept="image/*" @change="selectAvatar" />
      </label>
    </div>
  </div>
  <p v-if="error" class="form-error" role="alert">{{ error }}</p>
</template>
