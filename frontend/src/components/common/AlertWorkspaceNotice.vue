<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { useAlertsStore } from '@/stores/alerts'

defineProps<{ destination: string }>()
const alerts = useAlertsStore()
const dismissed = ref(false)
const firstAlert = computed(() => alerts.bannerAlerts[0] ?? null)
const severityClass = computed(() => ['danger','warning','info'].includes(String(firstAlert.value?.severity)) ? firstAlert.value!.severity : 'info')

onMounted(() => { void alerts.refresh().catch(() => undefined) })
</script>

<template>
  <div class="alert-workspace-notice">
  <router-link class="alert-workspace-entry" data-testid="alert-entry" :to="destination">提醒中心<span v-if="alerts.unreadCount" data-testid="alert-unread-badge">{{alerts.unreadCount}}</span></router-link>
  <aside v-if="alerts.unreadCount && firstAlert && !dismissed" data-testid="alert-banner" class="alert-workspace-banner" :data-severity="severityClass" role="status">
    <div><strong>{{ alerts.unreadCount }} 条提醒待查看</strong><p>{{ firstAlert.message }}</p></div>
    <router-link :to="destination">进入提醒中心</router-link>
    <button data-testid="dismiss-alert-banner" type="button" aria-label="关闭提醒横幅" @click="dismissed=true">×</button>
  </aside>
  </div>
</template>

<style scoped>
.alert-workspace-notice{position:relative}.alert-workspace-entry{position:absolute;z-index:2;right:18px;top:10px;display:inline-flex;align-items:center;gap:5px;min-height:34px;padding:4px 9px;border-radius:99px;background:#fff;box-shadow:var(--shadow-xs);font-size:12px;font-weight:700}.alert-workspace-entry span{display:inline-grid;place-items:center;min-width:19px;height:19px;padding:0 5px;border-radius:10px;color:#fff;background:var(--color-danger);font-size:10px}.alert-workspace-banner{position:relative;display:flex;align-items:center;gap:16px;padding:12px 150px 12px 16px;border-bottom:1px solid #f1dcae;background:#fff8e7;color:#714c12}.alert-workspace-banner[data-severity="danger"]{border-color:#f4b9b9;background:#fff0f0;color:#842c2c}.alert-workspace-banner[data-severity="info"]{border-color:var(--color-primary-light);background:var(--color-primary-lighter);color:#315fbe}.alert-workspace-banner div{min-width:0;flex:1}.alert-workspace-banner p{margin:2px 0 0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.alert-workspace-banner>a{flex:none;min-height:40px;display:inline-flex;align-items:center;font-weight:700}.alert-workspace-banner button{position:absolute;right:112px;top:8px;min-width:36px;min-height:36px;padding:0;color:inherit;background:transparent;font-size:20px}@media(max-width:560px){.alert-workspace-entry{right:10px}.alert-workspace-banner{align-items:flex-start;flex-wrap:wrap;gap:6px 12px;padding:52px 16px 10px}.alert-workspace-banner p{white-space:normal}.alert-workspace-banner>a{min-height:32px}.alert-workspace-banner button{right:112px}}
</style>
