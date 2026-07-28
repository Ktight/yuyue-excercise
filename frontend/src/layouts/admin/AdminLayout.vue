<script setup lang="ts">
import { computed, ref } from 'vue';
import { AppRouteView, MobileBottomNav } from '@/app/components';
import type { UserRole } from '@/generated/enums';
import { AccountActions } from '@/layouts/components';
import { sessionSummary } from '@/shared/session';
import { hasAdminCapability, type AdminCapability } from './admin-permissions';
import { resolveAdminWorkspace } from './admin-workspaces';

const sidebarOpen = ref(false);

const roleShell = computed(() => resolveAdminWorkspace(sessionSummary.value?.role));
const shellStyle = computed(() => ({
  '--role-accent': roleShell.value.accent,
  '--role-accent-strong': roleShell.value.accentStrong,
  '--role-accent-soft': roleShell.value.accentSoft,
  '--role-sidebar': roleShell.value.sidebar,
  '--role-sidebar-text': roleShell.value.sidebarText,
  '--mobile-nav-accent': roleShell.value.accent,
  '--color-brand': roleShell.value.accent,
  '--color-brand-hover': roleShell.value.accentStrong,
  '--color-brand-light': roleShell.value.accentSoft,
}));

interface AdminNavItem {
  label: string;
  key: string;
  to: string;
  capability?: AdminCapability;
}

const allNavItems: readonly AdminNavItem[] = [
  { label: '首页', key: 'dashboard', to: '/admin' },
  { label: '用户治理', key: 'users', to: '/admin/users', capability: 'platform-users' },
  { label: '公司管理', key: 'companies', to: '/admin/companies', capability: 'companies' },
  { label: '公司资料', key: 'company-profile', to: '', capability: 'company-profile' },
  { label: '门店管理', key: 'stores', to: '/admin/stores', capability: 'stores' },
  { label: '我的门店', key: 'store-profile', to: '', capability: 'store-profile' },
  { label: '学员管理', key: 'students', to: '/admin/students', capability: 'students' },
  {
    label: '课程模板',
    key: 'course-templates',
    to: '/admin/course-templates',
    capability: 'course-templates',
  },
  { label: '排课管理', key: 'scheduling', to: '/admin/schedules', capability: 'schedules' },
  { label: '预约管理', key: 'bookings', to: '/admin/bookings', capability: 'bookings' },
  { label: '签到考勤', key: 'attendance', to: '/admin/attendance', capability: 'attendance' },
  {
    label: '课堂档案模板',
    key: 'class-templates',
    to: '/admin/class-templates',
    capability: 'class-templates',
  },
  {
    label: '课时档案',
    key: 'class-records',
    to: '/admin/class-records',
    capability: 'class-records',
  },
  {
    label: '训练计划',
    key: 'training-plans',
    to: '/admin/training-plans',
    capability: 'training-plans',
  },
  { label: '阶段报告', key: 'reports', to: '/admin/reports', capability: 'reports' },
  { label: '数据看板', key: 'analytics', to: '/admin/analytics', capability: 'analytics' },
  { label: '提醒中心', key: 'reminders', to: '/admin/reminders', capability: 'reminders' },
];
const navItems = computed(() =>
  allNavItems
    .filter(
      (item) =>
        !item.capability ||
        hasAdminCapability(sessionSummary.value?.role as UserRole | undefined, item.capability),
    )
    .map((item) => {
      if (item.key === 'company-profile') {
        return { ...item, to: `/admin/companies/${sessionSummary.value?.companyId}` };
      }
      if (item.key === 'store-profile') {
        return { ...item, to: `/admin/stores/${sessionSummary.value?.storeId}` };
      }
      if (item.key === 'users' && sessionSummary.value?.role === 'company_admin') {
        return { ...item, label: '团队管理' };
      }
      return item;
    }),
);

const mobileNavItems = computed(() => {
  const role = sessionSummary.value?.role;
  if (role === 'super_admin') {
    return [
      { label: '首页', key: 'home', icon: '⌂', to: '/admin' },
      { label: '企业', key: 'companies', icon: '▣', to: '/admin/companies' },
      { label: '用户', key: 'users', icon: '♙', to: '/admin/users' },
      { label: '数据', key: 'data', icon: '▥', to: '/admin/analytics' },
      { label: '提醒', key: 'reminders', icon: '▤', to: '/admin/reminders' },
      { label: '我的', key: 'profile', icon: '●', to: '/profile' },
    ];
  }
  if (role === 'company_admin') {
    return [
      { label: '首页', key: 'home', icon: '⌂', to: '/admin' },
      { label: '门店', key: 'stores', icon: '▣', to: '/admin/stores' },
      { label: '团队', key: 'users', icon: '♙', to: '/admin/users' },
      { label: '课程', key: 'courses', icon: '▤', to: '/admin/schedules' },
      { label: '数据', key: 'data', icon: '▥', to: '/admin/analytics' },
      { label: '我的', key: 'profile', icon: '●', to: '/profile' },
    ];
  }
  return [
    { label: '首页', key: 'home', icon: '⌂', to: '/admin' },
    { label: '学员', key: 'students', icon: '♙', to: '/admin/students' },
    { label: '排课', key: 'schedules', icon: '▣', to: '/admin/schedules' },
    { label: '预约', key: 'bookings', icon: '▤', to: '/admin/bookings' },
    { label: '数据', key: 'data', icon: '▥', to: '/admin/analytics' },
    { label: '我的', key: 'profile', icon: '●', to: '/profile' },
  ];
});
</script>

<template>
  <div class="admin-layout" :data-role="roleShell.role" :style="shellStyle">
    <button
      class="admin-layout__menu-btn"
      aria-label="切换菜单"
      @click="sidebarOpen = !sidebarOpen"
    >
      <span class="admin-layout__menu-icon" />
    </button>

    <aside class="admin-layout__sidebar" :class="{ 'is-open': sidebarOpen }">
      <div class="admin-layout__brand">
        <span class="admin-layout__brand-mark">瑜</span>
        <span>{{ roleShell.brand }}</span>
        <small>{{ roleShell.scope }}</small>
      </div>
      <nav class="admin-layout__nav">
        <RouterLink
          v-for="item in navItems"
          :key="item.key"
          class="admin-layout__nav-item"
          :to="item.to"
          @click="sidebarOpen = false"
        >
          {{ item.label }}
        </RouterLink>
      </nav>
      <div class="admin-layout__identity">
        <span>{{ roleShell.badge }}</span>
        <strong>{{ roleShell.scope }}</strong>
        <small>权限范围由当前账号确定</small>
      </div>
    </aside>

    <div class="admin-layout__main">
      <header class="admin-layout__header">
        <div>
          <p class="admin-layout__scope">{{ roleShell.badge }} · {{ roleShell.scope }}</p>
          <h2 class="admin-layout__title">{{ roleShell.title }}</h2>
        </div>
        <div class="admin-layout__user-area">
          <slot name="header-extra" />
          <AccountActions />
        </div>
      </header>
      <div class="admin-layout__content">
        <AppRouteView />
      </div>
    </div>
    <MobileBottomNav :items="mobileNavItems" aria-label="管理端主导航" />
  </div>
</template>

<style scoped>
.admin-layout {
  display: flex;
  min-height: 100vh;
  background:
    radial-gradient(
      circle at 82% -20%,
      color-mix(in srgb, var(--role-accent) 7%, transparent),
      transparent 36%
    ),
    #fbfaf8;
}

.admin-layout__menu-btn {
  display: none;
  position: fixed;
  top: var(--space-3);
  left: var(--space-3);
  z-index: var(--z-overlay);
  padding: var(--space-2);
  background: var(--role-sidebar);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  cursor: pointer;
}

.admin-layout__menu-icon {
  display: block;
  width: 20px;
  height: 2px;
  background: var(--color-text-primary);
  position: relative;
}

.admin-layout__menu-icon::before,
.admin-layout__menu-icon::after {
  content: '';
  position: absolute;
  left: 0;
  width: 100%;
  height: 2px;
  background: var(--color-text-primary);
}

.admin-layout__menu-icon::before {
  top: -6px;
}

.admin-layout__menu-icon::after {
  top: 6px;
}

.admin-layout__sidebar {
  position: sticky;
  top: 0;
  width: 184px;
  height: 100vh;
  flex-shrink: 0;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  padding: var(--space-5) 0;
}

.admin-layout__brand {
  display: grid;
  grid-template-columns: 36px 1fr;
  gap: var(--space-1);
  align-items: center;
  padding: var(--space-1) var(--space-5) var(--space-6);
  font-size: var(--text-base);
  font-weight: var(--font-bold);
  color: var(--role-accent);
  border-bottom: 0;
  margin-bottom: var(--space-2);
}
.admin-layout__brand small {
  grid-column: 2;
  color: var(--color-text-tertiary);
  font-size: var(--text-xs);
  font-weight: var(--font-medium);
}
.admin-layout__brand-mark {
  display: grid;
  grid-row: 1 / span 2;
  width: 34px;
  height: 34px;
  place-items: center;
  color: #fff;
  font-family: Georgia, 'Noto Serif SC', serif;
  background: var(--role-accent);
  border-radius: 10px 10px 10px 3px;
  box-shadow: 0 8px 18px color-mix(in srgb, var(--role-accent) 22%, transparent);
}

.admin-layout__nav {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--space-1);
  min-height: 0;
  padding: 0 var(--space-3);
  overflow-y: auto;
}

.admin-layout__nav-item {
  display: block;
  padding: 0.7rem var(--space-3);
  font-size: var(--text-sm);
  color: color-mix(in srgb, var(--role-sidebar-text) 72%, white);
  text-decoration: none;
  border-radius: var(--radius-md);
  transition:
    background var(--transition-fast),
    color var(--transition-fast);
}

.admin-layout__nav-item:hover {
  background: var(--role-accent-soft);
  color: var(--role-accent);
}
.admin-layout__nav-item.router-link-active {
  background: linear-gradient(90deg, var(--role-accent-soft), rgba(255, 255, 255, 0.82));
  color: var(--role-accent);
  font-weight: var(--font-semibold);
}
.admin-layout__identity {
  display: grid;
  gap: 2px;
  margin: var(--space-4) var(--space-3) 0;
  padding: var(--space-3);
  color: var(--role-sidebar-text);
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid color-mix(in srgb, var(--role-accent) 14%, var(--color-border));
  border-radius: var(--radius-md);
}
.admin-layout__identity span {
  color: var(--role-accent);
  font-size: 10px;
  font-weight: var(--font-bold);
  letter-spacing: 0.12em;
}
.admin-layout__identity strong {
  font-size: var(--text-xs);
}
.admin-layout__identity small {
  color: var(--color-text-tertiary);
  font-size: 10px;
}
.admin-layout__main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.admin-layout__header {
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 58px;
  padding: var(--space-3) var(--space-6);
  background: rgba(255, 255, 255, 0.94);
  border-bottom: 1px solid var(--color-border);
}

.admin-layout__title {
  margin: 0;
  font-size: var(--text-base);
  font-weight: var(--font-semibold);
}
.admin-layout__scope {
  margin: 0 0 2px;
  color: var(--role-accent);
  font-size: var(--text-xs);
  font-weight: var(--font-semibold);
}

.admin-layout__content {
  flex: 1;
  padding: 0 var(--space-5);
  width: 100%;
  max-width: none;
  margin: 0 auto;
}

@media (max-width: 768px) {
  .admin-layout__menu-btn {
    display: flex;
  }

  .admin-layout__sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    z-index: var(--z-sticky);
    transform: translateX(-100%);
    transition: transform var(--transition-normal);
  }

  .admin-layout__sidebar.is-open {
    transform: translateX(0);
  }

  .admin-layout__header {
    padding-left: calc(var(--space-6) + 44px);
  }

  .admin-layout__content {
    padding: 0 0 calc(64px + var(--safe-area-inset-bottom));
  }

  .admin-layout__header {
    display: none;
  }
}
</style>
