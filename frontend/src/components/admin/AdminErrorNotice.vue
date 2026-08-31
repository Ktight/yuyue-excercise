<script setup lang="ts">
import type { AdminHttpFeedback } from './httpFeedback'
defineProps<{ feedback: AdminHttpFeedback | null }>()
defineEmits<{ retry: []; back: [] }>()
</script>

<template>
  <div v-if="feedback" class="admin-error-notice" role="alert" :data-status="feedback.status">
    <div><strong>{{ feedback.title }}</strong><p>{{ feedback.message }}</p></div>
    <button v-if="feedback.action === 'retry'" type="button" @click="$emit('retry')">刷新重试</button>
    <button v-else-if="feedback.action === 'back'" type="button" class="secondary" @click="$emit('back')">返回列表</button>
  </div>
</template>

<style scoped>
.admin-error-notice{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:16px 18px;border:1px solid #ffd7ce;border-radius:14px;background:#fff7f4;color:#713c30}.admin-error-notice p{margin:3px 0 0}.admin-error-notice button{flex:0 0 auto}@media(max-width:560px){.admin-error-notice{align-items:stretch;flex-direction:column}}
</style>
