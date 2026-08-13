<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { MobileBottomNav, type MobileNavItem } from '@newyoga/ui';
import { useSessionStore } from './session';
const route = useRoute(); const router = useRouter(); const session = useSessionStore();
const notice = ref(''); let noticeTimer: ReturnType<typeof setTimeout> | undefined;
onMounted(async () => { await session.restore(); if (!session.identity && !['/login', '/register'].includes(route.path)) router.replace('/login'); });
const nav = computed<MobileNavItem[]>(() => session.hasRole('coach')
  ? [{ key: 'home', label: '工作台' }, { key: 'courses', label: '课表' }, { key: 'members', label: '会员' }, { key: 'records', label: '记录' }, { key: 'data', label: '数据' }, { key: 'profile', label: '我的' }]
  : [{ key: 'home', label: '首页' }, { key: 'courses', label: '课程' }, { key: 'schedule', label: '日程' }, { key: 'records', label: '记录' }, { key: 'data', label: '数据' }, { key: 'profile', label: '我的' }]);
const active = computed(() => route.path.includes('members') ? 'members' : route.path.includes('records') ? 'records' : route.path.includes('profile') ? 'profile' : route.path.includes('courses') ? 'courses' : 'home');
function showUnavailable() { notice.value = '功能暂未开放'; clearTimeout(noticeTimer); noticeTimer = setTimeout(() => (notice.value = ''), 2600); }
function select(key: string) { if (['schedule', 'data'].includes(key)) { showUnavailable(); return; } if (key === 'home') router.push(session.hasRole('coach') ? '/coach' : '/member'); else router.push(`/${key}`); }
</script>
<template><main class="mobile-frame"><RouterView v-slot="{ Component }"><Transition :name="route.meta.authTransition ? 'auth-page-fade' : ''" mode="out-in"><component :is="Component" :key="route.path" /></Transition></RouterView><MobileBottomNav v-if="session.identity && !['/login', '/register', '/member', '/coach'].includes(route.path)" :items="nav" :active="active" @select="select" /><Transition name="notice-fade"><p v-if="notice" class="mobile-feature-notice app-feature-notice" role="status">{{ notice }}</p></Transition></main></template>
