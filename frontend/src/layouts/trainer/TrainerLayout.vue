<script setup lang="ts">
import { ref } from 'vue';
import { AppRouteView, MobileBottomNav } from '@/app/components';
import { AccountActions } from '@/layouts/components';

const sidebarOpen = ref(false);

const navItems = [
  { label: '首页', key: 'dashboard', to: '/trainer' },
  { label: '学员管理', key: 'students', to: '/trainer/students' },
  { label: '课程安排', key: 'schedule', to: '/trainer/schedules' },
  { label: '课程模板', key: 'course-templates', to: '/trainer/course-templates' },
  { label: '预约管理', key: 'bookings', to: '/trainer/bookings' },
  { label: '签到考勤', key: 'attendance', to: '/trainer/attendance' },
  { label: '课堂档案模板', key: 'class-templates', to: '/trainer/class-templates' },
  { label: '课时档案', key: 'records', to: '/trainer/class-records' },
  { label: '训练规划', key: 'plans', to: '/trainer/training-plans' },
  { label: '阶段报告', key: 'reports', to: '/trainer/reports' },
];

const mobileNavItems = [
  { label: '首页', key: 'home', icon: '⌂', to: '/trainer' },
  { label: '课程', key: 'courses', icon: '▣', to: '/trainer/schedules' },
  { label: '学员', key: 'students', icon: '♙', to: '/trainer/students' },
  { label: '记录', key: 'records', icon: '▤', to: '/trainer/class-records' },
  { label: '数据', key: 'data', icon: '▥', to: '/trainer/reports' },
  { label: '我的', key: 'profile', icon: '●', to: '/profile' },
];
</script>

<template>
  <div class="trainer-layout">
    <aside class="trainer-layout__sidebar" :class="{ 'is-open': sidebarOpen }">
      <div class="trainer-layout__brand">
        <span>瑜悦练 · 教练端</span>
        <small>专注授课与学员成长</small>
      </div>
      <nav class="trainer-layout__nav">
        <RouterLink
          v-for="item in navItems"
          :key="item.key"
          class="trainer-layout__nav-item"
          :to="item.to"
          @click="sidebarOpen = false"
        >
          {{ item.label }}
        </RouterLink>
      </nav>
    </aside>
    <button
      v-if="sidebarOpen"
      class="trainer-layout__backdrop"
      aria-label="关闭导航菜单"
      @click="sidebarOpen = false"
    />

    <div class="trainer-layout__main">
      <header class="trainer-layout__mobile-header">
        <button
          class="trainer-layout__menu-btn"
          aria-label="打开教练端完整菜单"
          :aria-expanded="sidebarOpen"
          @click="sidebarOpen = !sidebarOpen"
        >
          <span class="trainer-layout__menu-icon" />
        </button>
        <div>
          <small>瑜悦练 · 教练端</small>
          <strong>今日授课</strong>
        </div>
        <RouterLink to="/profile" aria-label="进入教练个人资料">教</RouterLink>
      </header>
      <header class="trainer-layout__header">
        <div>
          <h2 class="trainer-layout__title">今日授课工作台</h2>
        </div>
        <div class="trainer-layout__user-area">
          <slot name="header-extra" />
          <AccountActions />
        </div>
      </header>
      <div class="trainer-layout__content">
        <AppRouteView />
      </div>
    </div>

    <MobileBottomNav :items="mobileNavItems" aria-label="训练师主导航" />
  </div>
</template>

<style scoped>
.trainer-layout {
  display: flex;
  min-height: 100vh;
  --mobile-nav-accent: #247b72;
  --color-brand: #247b72;
  --color-brand-hover: #185f58;
  --color-brand-light: #e7f3f0;
  background: #f4f8f5;
}

.trainer-layout__menu-btn {
  display: none;
  position: fixed;
  top: var(--space-3);
  left: var(--space-3);
  z-index: var(--z-overlay);
  padding: var(--space-2);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  cursor: pointer;
}

.trainer-layout__mobile-header {
  display: none;
}

.trainer-layout__menu-icon {
  display: block;
  width: 20px;
  height: 2px;
  background: var(--color-text-primary);
  position: relative;
}

.trainer-layout__menu-icon::before,
.trainer-layout__menu-icon::after {
  content: '';
  position: absolute;
  left: 0;
  width: 100%;
  height: 2px;
  background: var(--color-text-primary);
}

.trainer-layout__menu-icon::before {
  top: -6px;
}

.trainer-layout__menu-icon::after {
  top: 6px;
}

.trainer-layout__sidebar {
  width: 240px;
  flex-shrink: 0;
  color: #f7fffc;
  background: #173f38;
  border-right: 0;
  display: flex;
  flex-direction: column;
  padding: var(--space-6) 0;
  box-shadow: none;
}

.trainer-layout__brand {
  display: grid;
  gap: var(--space-1);
  padding: 0 var(--space-6) var(--space-6);
  font-size: var(--text-lg);
  font-weight: var(--font-semibold);
  color: #fff;
  border-bottom: 1px solid rgba(255, 255, 255, 0.14);
  margin-bottom: var(--space-4);
}
.trainer-layout__brand small {
  color: rgba(255, 255, 255, 0.65);
  font-size: var(--text-xs);
  font-weight: var(--font-normal);
}

.trainer-layout__nav {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--space-1);
  min-height: 0;
  padding: 0 var(--space-3);
  overflow-y: auto;
}

.trainer-layout__nav-item {
  display: block;
  padding: var(--space-2) var(--space-3);
  font-size: var(--text-sm);
  color: rgba(255, 255, 255, 0.72);
  text-decoration: none;
  border-radius: var(--radius-md);
  transition:
    background var(--transition-fast),
    color var(--transition-fast);
}

.trainer-layout__nav-item:hover {
  color: #fff;
  background: rgba(255, 255, 255, 0.1);
}
.trainer-layout__nav-item.router-link-active {
  color: #173f38;
  background: #d9f2e8;
  font-weight: var(--font-semibold);
}
.trainer-layout__main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.trainer-layout__header {
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-4) var(--space-6);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.trainer-layout__title {
  margin: 0;
  font-size: var(--text-xl);
  font-weight: var(--font-semibold);
}

.trainer-layout__content {
  flex: 1;
  padding: var(--space-6);
  background: radial-gradient(circle at 90% 0, rgba(36, 123, 114, 0.08), transparent 28%), #f4f8f5;
}

@media (max-width: 768px) {
  .trainer-layout__menu-btn {
    position: static;
    display: grid;
    width: 44px;
    height: 44px;
    place-items: center;
    padding: 0;
  }

  .trainer-layout__mobile-header {
    position: sticky;
    top: 0;
    z-index: var(--z-sticky);
    display: grid;
    grid-template-columns: 44px minmax(0, 1fr) 44px;
    gap: 10px;
    align-items: center;
    min-height: var(--mobile-header-height);
    padding: 6px 16px;
    background: color-mix(in srgb, var(--mobile-surface) 96%, transparent);
    border-bottom: 1px solid var(--mobile-border);
    backdrop-filter: blur(14px);
  }

  .trainer-layout__mobile-header > div {
    display: grid;
    justify-items: center;
    line-height: 1.25;
  }

  .trainer-layout__mobile-header small {
    color: var(--color-brand);
    font-size: 10px;
    font-weight: var(--font-semibold);
  }

  .trainer-layout__mobile-header strong {
    color: var(--mobile-text);
    font-size: 14px;
  }

  .trainer-layout__mobile-header > a {
    display: grid;
    width: 36px;
    height: 36px;
    place-items: center;
    justify-self: end;
    color: #fff;
    font-weight: var(--font-semibold);
    text-decoration: none;
    background: var(--color-brand);
    border-radius: 50%;
  }

  .trainer-layout__sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    z-index: calc(var(--z-overlay) + 1);
    display: flex;
    width: min(84vw, 320px);
    padding-top: var(--space-16);
    transform: translateX(-100%);
    transition: transform var(--transition-normal);
  }

  .trainer-layout__sidebar.is-open {
    transform: translateX(0);
  }

  .trainer-layout__backdrop {
    position: fixed;
    inset: 0;
    z-index: var(--z-overlay);
    display: block;
    padding: 0;
    background: rgba(0, 0, 0, 0.3);
    border: 0;
  }

  .trainer-layout__header {
    display: none;
  }

  .trainer-layout__content {
    width: 100%;
    max-width: var(--mobile-content-max-width);
    margin: 0 auto;
    padding: 0 0 calc(var(--mobile-nav-height) + 12px + var(--safe-area-inset-bottom));
  }
}
</style>
