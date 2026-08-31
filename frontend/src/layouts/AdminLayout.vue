<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Icon } from 'vant'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAlertsStore } from '@/stores/alerts'
import AlertWorkspaceNotice from '@/components/common/AlertWorkspaceNotice.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const alerts = useAlertsStore()
const mobileMenuOpen = ref(false)
const items = computed(() => {
  const role = auth.user?.role
  return [
    role === 'super_admin' ? ['/admin/organizations', '公司管理', 'cluster-o'] : null,
    role === 'company_admin' && auth.user?.company_id ? [`/admin/organizations/${auth.user.company_id}`, '本公司', 'cluster-o'] : null,
    role === 'store_manager' && auth.user?.primary_store_id ? [`/admin/stores/${auth.user.primary_store_id}`, '主门店', 'shop-o'] : null,
    role !== 'store_manager' ? ['/admin/stores', '门店管理', 'shop-o'] : null,
    ['/admin/rooms', '教室管理', 'wap-home-o'],
    ['/admin/users', '用户管理', 'user-o'], ['/admin/students', '学员管理', 'friends-o'], ['/admin/course-templates', '课程模板', 'apps-o'],
    ['/admin/schedules', '排课日历', 'calendar-o'], ['/admin/bookings', '预约管理', 'todo-list-o'], ['/admin/registration-applications', '注册审核', 'passed'],
    ['/admin/class-records', '课时档案', 'records-o'], ['/admin/class-templates', '课时模板', 'description-o'],
  ].filter(Boolean) as [string, string, string][]
})
const accountItems = [
  ['/admin/profile', '我的资料', 'user-circle-o'],
  ['/admin/security', '账号安全', 'shield-o'],
  ['/admin/alerts', '提醒中心', 'bell'],
] as const
const closeMobileMenu = () => { mobileMenuOpen.value = false }
const isItemActive = (path: string, index: number) => route.path.startsWith(path) || (route.path === '/admin/home' && index === 0)
const navigateTo = async (path: string) => {
  await router.push(path)
  closeMobileMenu()
}
const onKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape' && mobileMenuOpen.value) closeMobileMenu()
}
watch(() => route.fullPath, closeMobileMenu)
onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <main class="admin-shell">
    <header class="admin-mobile-header">
      <div class="brand"><span class="brand-mark">N</span><span>NewYoga</span></div>
      <button
        class="admin-menu-button"
        type="button"
        aria-controls="admin-mobile-menu"
        :aria-expanded="mobileMenuOpen"
        :aria-label="mobileMenuOpen ? '关闭管理端导航' : '打开管理端导航'"
        @click="mobileMenuOpen = !mobileMenuOpen"
      >
        <span aria-hidden="true">{{ mobileMenuOpen ? '×' : '☰' }}</span>
      </button>
    </header>
    <aside class="admin-sidebar" aria-label="管理端导航">
      <div class="brand"><span class="brand-mark">N</span><span>NewYoga</span></div>
      <p class="scope">{{ auth.user?.role === 'super_admin' ? '平台范围' : auth.user?.role === 'company_admin' ? '本公司范围' : '所属门店范围' }}</p>
      <nav class="admin-primary-links" aria-label="管理功能">
        <router-link v-for="([path, label, icon], index) in items" :key="path" :to="path" :class="{ active: isItemActive(path, index) }"><Icon :name="icon" aria-hidden="true" />{{label}}</router-link>
      </nav>
      <nav class="account-links" aria-label="管理端账号导航">
        <router-link v-for="([path, label, icon]) in accountItems" :key="path" :to="path"><Icon :name="icon" aria-hidden="true" />{{ label }}<span v-if="path==='/admin/alerts'&&alerts.unreadCount" data-testid="alert-unread-badge" class="alert-count">{{alerts.unreadCount}}</span></router-link>
      </nav>
    </aside>
    <template v-if="mobileMenuOpen">
      <button class="admin-menu-backdrop" type="button" aria-label="关闭管理端导航" @click="closeMobileMenu" />
      <aside id="admin-mobile-menu" class="admin-mobile-menu" role="dialog" aria-modal="true" aria-label="管理端导航">
        <p class="scope">{{ auth.user?.role === 'super_admin' ? '平台范围' : auth.user?.role === 'company_admin' ? '本公司范围' : '所属门店范围' }}</p>
        <nav class="mobile-primary-links" aria-label="管理功能">
          <button
            v-for="([path, label, icon], index) in items"
            :key="path"
            type="button"
            :class="{ active: isItemActive(path, index) }"
            @click="navigateTo(path)"
          ><Icon :name="icon" aria-hidden="true" />{{ label }}</button>
        </nav>
        <nav class="mobile-account-links" aria-label="管理端账号导航">
          <a v-for="([path, label, icon]) in accountItems" :key="path" :href="router.resolve(path).href" @click.prevent="navigateTo(path)"><Icon :name="icon" aria-hidden="true" />{{ label }}<span v-if="path==='/admin/alerts'&&alerts.unreadCount" class="alert-count">{{alerts.unreadCount}}</span></a>
        </nav>
      </aside>
    </template>
    <section class="admin-content"><AlertWorkspaceNotice destination="/admin/alerts"/><router-view /></section>
  </main>
</template>

<style scoped>
.admin-shell { display:grid; grid-template-columns:248px minmax(0,1fr); min-height:100vh; background:#f8f9fb; }
.admin-mobile-header,.admin-mobile-menu,.admin-menu-backdrop { display:none; }
.admin-sidebar { position:sticky; top:0; height:100vh; background:#fff; border-right:1px solid #e5e7eb; }
.brand { display:flex; align-items:center; gap:12px; padding:22px 22px 7px; color:#111; font-size:19px; font-weight:700; letter-spacing:-.02em; }
.brand-mark { display:grid; place-items:center; width:40px; height:40px; border-radius:14px; color:#fff; background:#3b82f6; box-shadow:0 6px 16px rgb(59 130 246 / 20%); }
.scope { margin:0 74px 24px; color:#8a909b; font-size:12px; white-space:nowrap; }
.account-links { position:absolute; inset:auto 16px 22px; display:grid; gap:2px; padding:10px 0; border:1px solid #e5e7eb; border-radius:10px; background:#fff; font-size:13px; }
.account-links a { display:flex; align-items:center; gap:10px; min-height:40px; padding:7px 18px; color:#3b82f6; }
.alert-count{display:inline-grid;place-items:center;min-width:20px;height:20px;padding:0 6px;margin-left:6px;border-radius:10px;color:#fff;background:var(--color-danger);font-size:11px;font-weight:700}
.admin-content { min-width: 0; }
.admin-primary-links { display:grid; }
.admin-primary-links a { position:relative; display:flex; align-items:center; gap:12px; min-height:52px; padding:14px 22px; color:#20242c; font-size:14px; }
.admin-primary-links a .van-icon { color:#111827; font-size:20px; }
.admin-primary-links a.active { color:#111; background:#f8f9fa; font-weight:600; }
.admin-primary-links a.active::before { position:absolute; inset:11px auto 11px 0; width:3px; border-radius:0 4px 4px 0; background:#3b82f6; content:""; }
@media (max-width:720px) {
  .admin-mobile-header { position:sticky; top:0; z-index:30; display:flex; align-items:center; justify-content:space-between; min-width:0; height:64px; padding:8px 14px; border-bottom:1px solid var(--color-border); background:var(--color-surface); box-shadow:var(--shadow-xs); }
  .admin-mobile-header .brand { padding:0; font-size:17px; }
  .admin-mobile-header .brand-mark { width:34px; height:34px; }
  .admin-menu-button { display:grid; place-items:center; width:44px; min-width:44px; padding:0; color:var(--color-text); background:var(--color-primary-lighter); font-size:24px; line-height:1; }
  .admin-menu-backdrop { position:fixed; inset:64px 0 0; z-index:40; display:block; width:100%; min-height:0; padding:0; border-radius:0; background:rgb(26 29 35 / 42%); }
  .admin-mobile-menu { position:fixed; inset:64px 0 0 auto; z-index:50; display:flex; flex-direction:column; width:min(88vw,340px); max-width:100%; padding:20px 16px calc(24px + env(safe-area-inset-bottom)); overflow-y:auto; overscroll-behavior:contain; background:var(--color-surface); box-shadow:var(--shadow-lg); }
  .admin-mobile-menu .scope { margin:0 8px 14px; }
  .mobile-primary-links,.mobile-account-links { display:grid; gap:4px; }
  .mobile-primary-links button { display:flex; align-items:center; gap:10px; width:100%; min-width:0; padding:11px 12px; color:var(--color-text); background:transparent; text-align:left; }
  .mobile-primary-links button.active { color:var(--color-primary); background:var(--color-primary-lighter); font-weight:700; }
  .mobile-account-links { gap:0; padding-top:14px; margin-top:14px; border-top:1px solid var(--color-border); }
  .mobile-account-links a { display:flex; align-items:center; gap:10px; min-height:44px; padding:8px 12px; }
  .admin-content { grid-column:1; min-width:0; }
}
</style>
