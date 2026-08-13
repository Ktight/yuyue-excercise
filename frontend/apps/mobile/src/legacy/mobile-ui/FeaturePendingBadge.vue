<script setup lang="ts">
withDefaults(defineProps<{ label?: string }>(), {
  label: '待开发',
});
</script>

<template>
  <span class="feature-pending-badge" role="status">{{ label }}</span>
</template>
