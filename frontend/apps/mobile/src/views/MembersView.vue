<script setup lang="ts">
import { onMounted, ref } from 'vue'; import { peopleApi, type Member } from '@newyoga/api-client'; import { MobileTopBar } from '@newyoga/ui'; import { useRouter } from 'vue-router';
const router=useRouter(); const items=ref<Member[]>([]); onMounted(async()=>{items.value=(await peopleApi.members()).data});
</script>
<template><section class="screen"><MobileTopBar title="我的会员" @back="router.back()"/><div class="app-scroll list-page"><article v-for="item in items" :key="item.id" class="member-card"><img :src="item.avatar || '/avatar-placeholder.svg'" alt=""/><div><h2>{{ item.name }}</h2><p>{{ item.training_goal || '尚未填写训练目标' }}</p><small>{{ item.current_condition || '尚未填写当前情况' }}</small></div></article><p v-if="!items.length" class="empty-state">暂时没有负责的会员</p></div></section></template>
