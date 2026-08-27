<script setup lang="ts">
import { computed, ref } from 'vue'
import { PhImage, PhSpinnerGap, PhUploadSimple } from '@phosphor-icons/vue'

const props = withDefaults(defineProps<{
  modelValue: string
  label?: string
  hint?: string
  alt?: string
}>(), { label: '上传图片', hint: 'JPEG、PNG 或 WebP，最大 5 MB。', alt: '图片预览' })

const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
const busy = ref(false)
const error = ref('')
const preview = computed(() => props.modelValue)

function loadImage(file: File) {
  return new Promise<HTMLImageElement>((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const image = new Image()
    image.onload = () => {
      URL.revokeObjectURL(url)
      resolve(image)
    }
    image.onerror = () => {
      URL.revokeObjectURL(url)
      reject(new Error('invalid_image'))
    }
    image.src = url
  })
}

async function compactAvatar(file: File) {
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) throw new Error('type')
  if (file.size > 5 * 1024 * 1024) throw new Error('size')

  const image = await loadImage(file)
  const canvas = document.createElement('canvas')
  const context = canvas.getContext('2d')
  if (!context) throw new Error('canvas')

  for (const size of [72, 64, 56, 48, 40, 32]) {
    canvas.width = size
    canvas.height = size
    context.clearRect(0, 0, size, size)
    const sourceSize = Math.min(image.naturalWidth, image.naturalHeight)
    const sourceX = (image.naturalWidth - sourceSize) / 2
    const sourceY = (image.naturalHeight - sourceSize) / 2
    context.drawImage(image, sourceX, sourceY, sourceSize, sourceSize, 0, 0, size, size)
    for (const quality of [0.72, 0.58, 0.44, 0.32]) {
      const value = canvas.toDataURL('image/webp', quality)
      if (value.length <= 1024) return value
    }
  }
  throw new Error('compact')
}

async function selectImage(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  busy.value = true
  error.value = ''
  try {
    emit('update:modelValue', await compactAvatar(file))
  } catch (reason) {
    error.value = reason instanceof Error && reason.message === 'size'
      ? '图片不能超过 5 MB。'
      : '请选择有效的 JPEG、PNG 或 WebP 图片。'
  } finally {
    busy.value = false
    input.value = ''
  }
}
</script>

<template>
  <div class="image-upload-control">
    <label class="avatar-upload image-upload-field">
      <img v-if="preview" :src="preview" :alt="alt" />
      <i v-else><PhImage :size="22" /></i>
      <span>
        <strong><PhSpinnerGap v-if="busy" :size="14" class="spin" /><PhUploadSimple v-else :size="14" />{{ busy ? '正在处理' : label }}</strong>
        <small>{{ hint }}</small>
      </span>
      <input type="file" accept="image/jpeg,image/png,image/webp" :disabled="busy" @change="selectImage" />
    </label>
    <button v-if="preview" type="button" class="image-remove" @click="emit('update:modelValue', '')">移除图片</button>
    <small v-if="error" class="field-error">{{ error }}</small>
  </div>
</template>
