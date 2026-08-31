<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { roleHome } from '@/router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
onMounted(async () => {
  await new Promise<void>((resolve) => window.setTimeout(resolve, 180))
  try { await auth.restoreSession() } catch { auth.logout() }
  await router.replace(auth.user ? roleHome(auth.user.role) : '/login')
})
</script>

<template><main class="splash"><div class="splash-mark" aria-hidden="true">N</div><h1>NewYoga</h1><p>训练有迹，成长可见</p><span class="sr-only">正在恢复登录状态</span></main></template>

<style scoped>
.splash { min-height:100vh; display:grid; place-items:center; align-content:center; gap:10px; padding:24px; background:var(--color-bg); }
.splash h1,.splash p { margin:0; }.splash h1 { color:var(--color-text);font-weight:600;letter-spacing:-.04em; }.splash p { color:var(--color-text-secondary); }
.splash-mark { display:grid;place-items:center;width:64px;height:64px;border-radius:var(--radius-xl);color:#fff;background:var(--color-primary);font-size:28px;font-weight:700;box-shadow:var(--shadow-sm) }
</style>
