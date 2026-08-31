<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ status: string; label?: string }>()
const labels: Record<string, string> = {
  active:'启用', disabled:'停用', not_started:'未生效', expiring:'即将到期', expired:'已到期',
  draft:'草稿', published:'已发布', cancelled:'已取消', completed:'已完成', pending:'待审核',
  approved:'已通过', rejected:'已拒绝', present:'出勤', late:'迟到', absent:'缺席', leave:'请假',
}
const text = computed(() => props.label || labels[props.status] || props.status)
</script>

<template><span class="status-badge" :class="`is-${status}`"><i aria-hidden="true" />{{ text }}</span></template>

<style scoped>
.status-badge { display:inline-flex; align-items:center; gap:6px; padding:4px 10px; border-radius:6px; color:var(--color-text-secondary); background:var(--color-border-light); font-size:12px; font-weight:600; }
i { width:6px; height:6px; border-radius:50%; background:currentColor; }
.is-active,.is-approved,.is-published,.is-present,.is-completed { color:#2f8550; background:#eef9f1; }
.is-disabled,.is-cancelled,.is-rejected,.is-expired,.is-absent { color:#b54747; background:#fff0f0; }
.is-expiring,.is-late,.is-pending { color:#c45f40; background:var(--color-accent-light); }
.is-not_started,.is-draft,.is-leave { color:var(--color-primary); background:var(--color-primary-lighter); }
</style>
