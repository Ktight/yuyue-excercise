<script setup lang="ts">
import { computed } from 'vue'
import { Icon } from 'vant'

import { getAdminPageDefinition, type AdminPageId } from '@/views/admin/adminPageCatalog'
import { adminPages } from '@/router/pageRegistry'
import { useAuthStore } from '@/stores/auth'

const props = withDefaults(defineProps<{ pageId: AdminPageId; embedded?: boolean }>(), { embedded: false })
const auth = useAuthStore()
const page = computed(() => getAdminPageDefinition(props.pageId))
const routeDefinition = computed(() => adminPages.find((item) => item.id === props.pageId))
const roleLabel = computed(() => ({
  super_admin: '平台全部公司', company_admin: '当前公司全部门店', store_manager: '所属主门店',
  trainer: '负责学员与授课场次', student: '本人',
}[auth.user?.role ?? 'super_admin']))
const isLive = computed(() => page.value.maturity.includes('LIVE-V2') && !page.value.maturity.startsWith('LEGACY'))
const maturityLabel = computed(() => page.value.maturity === 'LIVE-V2' ? '已开放' : page.value.maturity === 'PARTIAL-LIVE-V2' ? '部分开放' : '开发中')
</script>

<template>
  <section class="admin-workspace-page" :class="{ embedded, 'dashboard-page': page.id==='ADM01' }" :data-page-id="page.id" :data-route-path="routeDefinition?.path">
    <header class="workspace-hero">
      <div>
        <p class="workspace-eyebrow">{{ page.eyebrow }}</p>
        <h1>{{ page.title }}</h1>
        <p class="workspace-summary">{{ page.summary }}</p>
      </div>
      <div class="workspace-actions">
        <router-link v-if="page.id==='ADM01'" class="workspace-alert-link" to="/admin/alerts"><Icon name="bell" aria-hidden="true" />提醒中心</router-link>
        <span class="maturity-badge" :class="{ live: isLive }">{{ maturityLabel }}</span>
      </div>
    </header>

    <div v-if="page.id!=='ADM01'" class="scope-indicator" role="status">
      <span class="scope-dot" aria-hidden="true" />
      <div><strong>当前数据范围</strong><small>{{ roleLabel }} · 系统会按登录身份核验可见范围</small></div>
    </div>

    <div v-if="page.unavailable?.length" class="pending-notice" role="status">
      <div class="pending-mark" aria-hidden="true"><Icon name="clock-o" /></div>
      <div><strong>暂未开放</strong><p v-for="item in page.unavailable" :key="item">{{ item }}</p></div>
    </div>

    <slot />
  </section>
</template>

<style scoped>
.admin-workspace-page { --workspace-blue:#3b82f6; --workspace-ink:#111; --workspace-muted:#6b7280; display:grid; gap:20px; width:min(100%,1280px); margin:0 auto; padding:32px; color:var(--workspace-ink); overflow-x:clip; }
.admin-workspace-page.dashboard-page { width:100%; max-width:none; gap:0; padding:0; }
.admin-workspace-page.embedded { padding:0; }
.workspace-hero { display:flex; align-items:flex-start; justify-content:space-between; gap:24px; padding:24px; border:1px solid var(--color-border); border-radius:var(--radius-lg); background:#fff; box-shadow:var(--shadow-xs); }
.workspace-eyebrow { margin:0 0 8px; color:var(--workspace-blue); font-size:12px; font-weight:700; letter-spacing:.08em; text-transform:uppercase; }
h1 { margin:0; font-size:clamp(24px,3vw,34px); font-weight:600; letter-spacing:-.04em; line-height:1.2; }
.workspace-summary { max-width:720px; margin:10px 0 0; color:var(--workspace-muted); }
.maturity-badge { flex:0 0 auto; padding:7px 12px; border:1px solid #e4e8ef; border-radius:999px; color:#6c7380; background:#f5f6f8; font-size:12px; font-weight:700; }
.maturity-badge.live { border-color:#c8dcff; color:#376fc7; background:#edf4ff; }
.workspace-actions { display:flex; align-items:center; gap:16px; }
.workspace-alert-link { display:inline-flex; align-items:center; gap:8px; min-height:40px; color:#3478db; font-size:14px; font-weight:600; }
.dashboard-page .workspace-hero { align-items:center; padding:18px 30px; border:0; border-bottom:1px solid #e5e7eb; border-radius:0; background:#fff; box-shadow:none; }
.dashboard-page .workspace-hero>div:first-child { display:flex; align-items:baseline; gap:24px; min-width:0; }
.dashboard-page .workspace-eyebrow { display:none; }
.dashboard-page h1 { flex:0 0 auto; font-size:24px; font-weight:600; letter-spacing:-.035em; }
.dashboard-page .workspace-summary { margin:0; color:#7a818e; font-size:14px; }
.scope-indicator,.pending-notice { display:flex; align-items:flex-start; gap:12px; padding:16px 18px; border-radius:var(--radius-lg); }
.scope-indicator { border:1px solid var(--color-border); background:#fff; }
.scope-dot { width:10px; height:10px; margin-top:5px; border-radius:50%; background:var(--workspace-blue); box-shadow:0 0 0 5px #dce9ff; }
.scope-indicator div,.pending-notice div { display:grid; gap:3px; }
.scope-indicator small,.section-card small { color:var(--workspace-muted); }
.pending-notice { border:1px solid #ffe1d8; background:#fff7f4; }
.pending-mark { display:grid!important; place-items:center; width:30px; height:30px; border-radius:10px; color:#c55439; background:#fff0ec; font-weight:800; }
.pending-notice p { margin:2px 0; color:#7c625b; }
@media (max-width:640px){.admin-workspace-page{padding:18px 14px}.admin-workspace-page.dashboard-page{padding:0}.workspace-hero{display:grid;padding:21px 18px}.dashboard-page .workspace-hero{display:flex;padding:14px}.dashboard-page .workspace-hero>div:first-child{display:grid;gap:2px}.dashboard-page .workspace-summary{display:none}.workspace-actions{gap:10px}.workspace-alert-link{font-size:0}.workspace-alert-link .van-icon{font-size:20px}.maturity-badge{justify-self:start}}
</style>
