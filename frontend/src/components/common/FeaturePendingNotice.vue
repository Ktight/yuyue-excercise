<script setup lang="ts">
withDefaults(defineProps<{ title?: string; description?: string; compact?: boolean }>(), {
  title: '功能开发中',
  description: '该功能正在建设中，暂不可操作。',
  compact: false,
})
</script>

<template>
  <section class="pending-notice" :class="{ compact }" role="status" data-testid="feature-pending">
    <span class="pending-icon" aria-hidden="true">⌁</span>
    <div><strong>{{ title }}</strong><p>{{ description }}</p></div>
  </section>
</template>

<style scoped>
.pending-notice { display:flex; align-items:flex-start; gap:14px; padding:20px; border:1px solid var(--color-primary-light); border-radius:var(--radius-md); background:var(--color-primary-lighter); color:var(--color-text); }
.pending-notice.compact { padding:12px 14px; }
.pending-icon { display:grid; place-items:center; width:32px; height:32px; flex:0 0 32px; border-radius:10px; color:#fff; background:var(--color-primary); font-size:20px; }
p { margin:4px 0 0; color:var(--color-text-secondary); font-size:13px; }
</style>
