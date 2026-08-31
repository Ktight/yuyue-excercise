<script setup lang="ts">
import axios from 'axios'
import { computed } from 'vue'

const props = defineProps<{ error: unknown; fallback?: string }>()
const details = computed(() => {
  if (!props.error) return null
  if (axios.isAxiosError(props.error)) {
    const data = props.error.response?.data as { error?: { code?: string; message?: string }; detail?: string } | undefined
    return { status: props.error.response?.status, code: data?.error?.code, message: data?.error?.message || data?.detail || props.fallback || '操作未完成' }
  }
  return { status: undefined, code: undefined, message: props.fallback || '操作未完成，请稍后重试' }
})
</script>

<template>
  <section v-if="details" class="conflict" role="alert">
    <strong>{{ details.status === 409 ? '数据已发生变化' : details.status === 403 ? '当前账号无权操作' : '操作未完成' }}</strong>
    <p>{{ details.message }}</p>
    <code v-if="details.code">{{ details.code }}</code>
    <slot name="action" />
  </section>
</template>

<style scoped>
.conflict { padding:14px 16px; border-left:4px solid var(--color-accent); border-radius:10px; background:var(--color-accent-light); }
.conflict p { margin:4px 0; color:var(--color-text); }
.conflict code { color:var(--color-text-secondary); font-size:12px; }
</style>
