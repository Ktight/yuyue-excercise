<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { AUTHENTICATION_REQUIRED_EVENT } from '@newyoga/api-client';
import { subscribeSessionChanges, useSessionStore } from './session';
const route = useRoute(); const router = useRouter(); const session = useSessionStore();
let stopSessionSync: (() => void) | undefined;
const publicPaths = new Set(['/login', '/register']);
function roleHome() {
  if (session.hasRole('coach')) return '/coach';
  if (session.hasRole('member')) return '/member';
  return null;
}
function routeMatchesRole() {
  if (route.path === '/coach') return session.hasRole('coach');
  if (route.path === '/member') return session.hasRole('member');
  return true;
}
async function reconcileSession() {
  await session.restore();
  if (publicPaths.has(route.path)) {
    const destination = roleHome();
    if (session.identity && destination) await router.replace(destination);
    return;
  }
  if (!session.identity) { await router.replace('/login'); return; }
  if (!routeMatchesRole()) await router.replace(roleHome() ?? '/login');
}
function reconcileVisibleSession() { if (document.visibilityState === 'visible') void reconcileSession(); }
function redirectExpiredSession() {
  session.identity = null;
  if (!publicPaths.has(route.path)) void router.replace({ path: '/login', query: { reason: 'expired' } });
}
onMounted(() => {
  if (!session.initialized) void reconcileSession();
  stopSessionSync = subscribeSessionChanges(() => void reconcileSession());
  window.addEventListener('focus', reconcileSession);
  document.addEventListener('visibilitychange', reconcileVisibleSession);
  window.addEventListener(AUTHENTICATION_REQUIRED_EVENT, redirectExpiredSession);
});
onUnmounted(() => {
  stopSessionSync?.();
  window.removeEventListener('focus', reconcileSession);
  document.removeEventListener('visibilitychange', reconcileVisibleSession);
  window.removeEventListener(AUTHENTICATION_REQUIRED_EVENT, redirectExpiredSession);
});
</script>
<template><main class="mobile-frame"><RouterView v-slot="{ Component }"><Transition :name="route.meta.authTransition ? 'auth-page-fade' : ''" mode="out-in"><component :is="Component" :key="route.path" /></Transition></RouterView></main></template>
