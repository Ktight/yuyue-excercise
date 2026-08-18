<script setup lang="ts">
import { PhSpinnerGap } from '@phosphor-icons/vue'
defineProps<{ loading?: boolean; error?: string; empty?: string }>()
defineEmits<{ retry: [] }>()
</script>
<template>
  <div v-if="loading" class="state-card"><PhSpinnerGap :size="28" class="spin" /><p>正在读取工作空间…</p></div>
  <div v-else-if="error" class="state-card error-state"><p>{{ error }}</p><button @click="$emit('retry')">重新加载</button></div>
  <p v-else-if="empty" class="empty">{{ empty }}</p>
  <slot v-else />
</template>
