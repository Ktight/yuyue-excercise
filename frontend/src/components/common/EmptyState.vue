<script setup lang="ts">
withDefaults(defineProps<{ title: string; description?: string; actionText?: string }>(), {
  description: '', actionText: '',
})
defineEmits<{ action: [] }>()
</script>

<template>
  <van-empty :description="title">
    <p v-if="description" class="description">{{ description }}</p>
    <van-button v-if="actionText" type="primary" size="small" @click="$emit('action')">{{ actionText }}</van-button>
  </van-empty>
</template>

<style scoped>
.description { margin: 0 0 16px; color: #7a817d; text-align: center; }
</style>
