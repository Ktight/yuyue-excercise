<script setup lang="ts">
import { useRoute } from 'vue-router'
import FeaturePendingNotice from '@/components/common/FeaturePendingNotice.vue'

const route = useRoute()
</script>

<template>
  <main class="common-page placeholder" data-testid="page-placeholder">
    <header class="page-heading"><p class="eyebrow">{{ route.meta.pageId }}</p><h1>{{ route.meta.title }}</h1></header>
    <FeaturePendingNotice :description="route.meta.maturity === 'legacy' ? '该功能正在调整中，当前暂不可操作。' : '该功能正在建设中，暂不可操作。'" />
  </main>
</template>
