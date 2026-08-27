<script setup lang="ts">
import { onMounted, ref } from 'vue'; import { recordApi, type TrainingRecord } from '@newyoga/api-client'; import { MediaCarousel, MobileTopBar } from '@newyoga/ui'; import { useRouter } from 'vue-router';
const router=useRouter(); const items=ref<TrainingRecord[]>([]); onMounted(async()=>{items.value=(await recordApi.list()).data});
</script>
<template><section class="screen"><MobileTopBar title="训练记录" @back="router.back()"/><div class="app-scroll list-page"><article v-for="item in items" :key="item.id" class="record-card"><MediaCarousel v-if="item.media.length" compact :items="item.media.map(media=>({src:media.access_url,alt:media.original_filename,kind:media.media_type}))"/><time>{{ new Date(item.starts_at).toLocaleDateString('zh-CN') }}</time><h2>{{ item.action_teaching || '本节训练记录' }}</h2><p>{{ item.completion_notes || item.follow_up_advice || '教练尚未填写效果反馈' }}</p></article><p v-if="!items.length" class="empty-state">还没有训练记录</p></div></section></template>
