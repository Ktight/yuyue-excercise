<script setup lang="ts">
defineProps<{ modelValue: boolean; title: string; message: string; confirmText?: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: boolean]; confirm: []; cancel: [] }>()

function close(cancelled: boolean) {
  emit('update:modelValue', false)
  if (cancelled) emit('cancel')
  else emit('confirm')
}
</script>

<template>
  <div v-if="modelValue" class="backdrop" role="presentation" @click.self="close(true)">
    <section class="dialog" role="dialog" aria-modal="true" :aria-label="title">
      <h2>{{ title }}</h2>
      <p>{{ message }}</p>
      <div class="actions">
        <van-button @click="close(true)">返回</van-button>
        <van-button data-testid="confirm-action" type="danger" @click="close(false)">{{ confirmText || '确认' }}</van-button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.backdrop { position: fixed; z-index: 2000; inset: 0; display: grid; place-items: center; padding: 24px; background: rgb(17 24 39 / 45%); }
.dialog { width: min(100%, 420px); padding: 24px; border:1px solid var(--color-border); border-radius: var(--radius-lg); background: white; box-shadow: var(--shadow-sm); }
.dialog h2 { margin: 0 0 12px; }
.dialog p { color: #626b66; line-height: 1.6; }
.actions { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }
</style>
