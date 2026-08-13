<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { MobileBottomNav, type MobileNavItem } from '@newyoga/ui';
import { subscribeSessionChanges, useSessionStore } from './session';
const route = useRoute(); const router = useRouter(); const session = useSessionStore();
const notice = ref(''); let noticeTimer: ReturnType<typeof setTimeout> | undefined;
let stopSessionSync: (() => void) | undefined;
const publicPaths = new Set(['/login', '/register']);
function roleHome() { return session.hasRole('coach') ? '/coach' : session.hasRole('member') ? '/member' : '/profile'; }
function routeMatchesRole() {
  if (route.path === '/coach' || route.path === '/members') return session.hasRole('coach');
  if (route.path === '/member') return session.hasRole('member');
  return true;
}
async function reconcileSession() {
  await session.restore();
  if (publicPaths.has(route.path)) {
    if (session.identity) await router.replace(roleHome());
    return;
  }
  if (!session.identity) { await router.replace('/login'); return; }
  if (!routeMatchesRole()) await router.replace(roleHome());
}
function reconcileVisibleSession() { if (document.visibilityState === 'visible') void reconcileSession(); }
onMounted(() => {
  if (!session.initialized) void reconcileSession();
  stopSessionSync = subscribeSessionChanges(() => void reconcileSession());
  window.addEventListener('focus', reconcileSession);
  document.addEventListener('visibilitychange', reconcileVisibleSession);
});
onUnmounted(() => {
  stopSessionSync?.();
  window.removeEventListener('focus', reconcileSession);
  document.removeEventListener('visibilitychange', reconcileVisibleSession);
});
const nav = computed<MobileNavItem[]>(() => session.hasRole('coach')
  ? [{ key: 'home', label: '工作台' }, { key: 'courses', label: '课表' }, { key: 'members', label: '会员' }, { key: 'records', label: '记录' }, { key: 'data', label: '数据' }, { key: 'profile', label: '我的' }]
  : [{ key: 'home', label: '首页' }, { key: 'courses', label: '课程' }, { key: 'schedule', label: '日程' }, { key: 'records', label: '记录' }, { key: 'data', label: '数据' }, { key: 'profile', label: '我的' }]);
const active = computed(() => route.path.includes('members') ? 'members' : route.path.includes('records') ? 'records' : route.path.includes('profile') ? 'profile' : route.path.includes('courses') ? 'courses' : 'home');
function showUnavailable() { notice.value = '功能暂未开放'; clearTimeout(noticeTimer); noticeTimer = setTimeout(() => (notice.value = ''), 2600); }
function select(key: string) { if (['schedule', 'data'].includes(key)) { showUnavailable(); return; } if (key === 'home') router.push(session.hasRole('coach') ? '/coach' : '/member'); else router.push(`/${key}`); }
</script>
<template><main class="mobile-frame"><RouterView v-slot="{ Component }"><Transition :name="route.meta.authTransition ? 'auth-page-fade' : ''" mode="out-in"><component :is="Component" :key="route.path" /></Transition></RouterView><MobileBottomNav v-if="session.identity && !['/login', '/register', '/member', '/coach'].includes(route.path)" :items="nav" :active="active" @select="select" /><Transition name="notice-fade"><p v-if="notice" class="mobile-feature-notice app-feature-notice" role="status">{{ notice }}</p></Transition></main></template>
