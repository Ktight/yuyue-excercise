<script setup lang="ts">
withDefaults(defineProps<{
  state: 'loading' | 'empty' | 'error' | 'forbidden' | 'ready'
  title?: string
  description?: string
  actionText?: string
}>(), { title: '', description: '', actionText: '' })
defineEmits<{ action: [] }>()
</script>

<template>
  <div v-if="state !== 'ready'" class="async-state" :data-state="state" :role="state === 'error' ? 'alert' : 'status'">
    <van-loading v-if="state === 'loading'" color="var(--color-primary)" size="28" />
    <span v-else class="state-mark" aria-hidden="true">{{ state === 'forbidden' ? '!' : state === 'error' ? '×' : '○' }}</span>
    <h2>{{ title || ({ loading: '正在加载', empty: '暂无内容', error: '加载失败', forbidden: '无权访问' }[state]) }}</h2>
    <p v-if="description">{{ description }}</p>
    <button v-if="actionText" type="button" @click="$emit('action')">{{ actionText }}</button>
  </div>
  <slot v-else />
</template>

<style scoped>
.async-state { min-height:220px; display:grid; place-items:center; align-content:center; gap:10px; padding:28px; text-align:center; border:1px solid var(--color-border); border-radius:var(--radius-lg); background:#fff; }
.async-state h2,.async-state p { margin:0; }
.async-state h2 { font-size:18px; }
.async-state p { color:var(--color-text-secondary); font-size:14px; }
.state-mark { display:grid; place-items:center; width:42px; height:42px; border-radius:50%; color:var(--color-primary); background:var(--color-primary-lighter); font-size:22px; font-weight:700; }
[data-state="error"] .state-mark,[data-state="forbidden"] .state-mark { color:var(--color-danger); background:#fff0f0; }
</style>
