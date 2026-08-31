<script setup lang="ts">
withDefaults(defineProps<{ show: boolean; text?: string }>(), { text: '加载中…' })
</script>

<template>
  <div v-if="show" class="loading-state" role="status" aria-live="polite">
    <van-loading color="#3f6f5a" vertical>{{ text }}</van-loading>
  </div>
</template>

<style scoped>
.loading-state { display: grid; min-height: 180px; place-items: center; }
</style>
