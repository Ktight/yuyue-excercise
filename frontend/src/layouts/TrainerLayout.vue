<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AlertWorkspaceNotice from '@/components/common/AlertWorkspaceNotice.vue'
import { useAlertsStore } from '@/stores/alerts'

const route = useRoute()
const router = useRouter()
const alerts = useAlertsStore()
const active = computed(() => route.path)
const navigate = (path: string | number) => router.push(String(path))
</script>

<template>
  <main class="mobile-shell">
    <nav v-if="/^\/trainer\/(profile|security|alerts)/.test(route.path)" class="account-preview-links" aria-label="训练师账号导航"><router-link to="/trainer/profile">我的资料</router-link><router-link to="/trainer/security">账号安全</router-link><router-link to="/trainer/alerts">提醒中心<span v-if="alerts.unreadCount" data-testid="alert-unread-badge" class="alert-count">{{alerts.unreadCount}}</span></router-link></nav>
    <AlertWorkspaceNotice destination="/trainer/alerts"/>
    <section class="mobile-content"><router-view /></section>
    <van-tabbar :model-value="active" fixed safe-area-inset-bottom @change="navigate">
      <van-tabbar-item name="/trainer/home" icon="home-o">首页</van-tabbar-item>
      <van-tabbar-item name="/trainer/schedule" icon="calendar-o">课表</van-tabbar-item>
      <van-tabbar-item name="/trainer/students" icon="friends-o">学员</van-tabbar-item>
      <van-tabbar-item name="/trainer/records" icon="edit">记录</van-tabbar-item>
      <van-tabbar-item name="/trainer/data" icon="chart-trending-o">数据</van-tabbar-item>
      <van-tabbar-item name="/trainer/profile" icon="user-o">我的</van-tabbar-item>
    </van-tabbar>
  </main>
</template>

<style scoped>
.mobile-shell { min-height:100vh; background:var(--color-bg); }
.mobile-content { padding-bottom: 72px; }
.account-preview-links { display:flex; justify-content:flex-end; gap:6px; padding:12px 16px 0; color:var(--color-text-secondary); font-size:12px; }
.account-preview-links a{display:inline-flex;align-items:center;min-height:36px;padding:7px 10px;border:1px solid var(--color-border);border-radius:999px;color:var(--color-text);background:#fff;font-weight:600}
.account-preview-links a.router-link-active{border-color:var(--color-text);background:var(--color-text);color:#fff}
.alert-count{display:inline-grid;place-items:center;min-width:18px;height:18px;padding:0 5px;margin-left:4px;border-radius:9px;color:#fff;background:var(--color-danger);font-size:10px;font-weight:700}
:deep(.van-tabbar) { min-height:60px;border-top:1px solid var(--color-border);background:#fff;box-shadow:0 -4px 18px rgb(0 0 0 / 4%); }
:deep(.van-tabbar-item){color:var(--color-text-secondary);font-weight:500}
:deep(.van-tabbar-item--active){color:var(--color-text)}
:deep(.van-tabbar-item__icon) { position:relative; }
:deep(.van-tabbar-item__icon .van-badge--fixed) { top:-5px; right:-24px; width:max-content; min-width:28px; max-width:36px; height:14px; padding:0 4px; overflow:visible; border:1px solid #fff; border-radius:7px; font-size:8px; line-height:12px; white-space:nowrap; word-break:keep-all; writing-mode:horizontal-tb; transform:none; }
</style>
