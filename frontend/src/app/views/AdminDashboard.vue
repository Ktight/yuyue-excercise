<script setup lang="ts">
import { computed } from 'vue';
import { sessionSummary } from '@/shared/session';

const dashboardContent = {
  super_admin: {
    eyebrow: 'PLATFORM CONTROL',
    title: '平台总控台',
    lead: '关注企业增长、账号治理与全平台运营健康度。',
    shortcuts: [
      {
        title: '公司管理',
        description: '管理租户、合同与服务状态',
        to: '/admin/companies',
        mark: '企',
      },
      { title: '用户治理', description: '维护平台及企业管理账号', to: '/admin/users', mark: '权' },
      {
        title: '门店全景',
        description: '查看各企业门店与运营范围',
        to: '/admin/stores',
        mark: '店',
      },
      {
        title: '平台数据',
        description: '查看跨组织经营指标与提醒',
        to: '/admin/analytics',
        mark: '数',
      },
    ],
  },
  company_admin: {
    eyebrow: 'COMPANY OPERATIONS',
    title: '企业运营台',
    lead: '统筹旗下门店、员工、课程与会员服务质量。',
    shortcuts: [
      {
        title: '团队管理',
        description: '维护公司管理员、店长与教练',
        to: '/admin/users',
        mark: '人',
      },
      {
        title: '门店管理',
        description: '查看门店、场地与经营状态',
        to: '/admin/stores',
        mark: '店',
      },
      {
        title: '排课统筹',
        description: '协调跨门店课程与教练资源',
        to: '/admin/schedules',
        mark: '课',
      },
      {
        title: '经营报告',
        description: '跟踪训练服务与阶段成果',
        to: '/admin/reports',
        mark: '报',
      },
    ],
  },
  store_manager: {
    eyebrow: 'STORE OPERATIONS',
    title: '今日门店工作台',
    lead: '快速处理今日课程、预约、签到与学员服务。',
    shortcuts: [
      {
        title: '今日排课',
        description: '检查课程、教练与场地安排',
        to: '/admin/schedules',
        mark: '课',
      },
      {
        title: '预约管理',
        description: '查看预约与处理临时变更',
        to: '/admin/bookings',
        mark: '约',
      },
      {
        title: '签到考勤',
        description: '处理到店签到与出勤异常',
        to: '/admin/attendance',
        mark: '勤',
      },
      {
        title: '学员服务',
        description: '维护会员、档案与训练安排',
        to: '/admin/students',
        mark: '学',
      },
    ],
  },
} as const;

const content = computed(() => {
  const role = sessionSummary.value?.role as keyof typeof dashboardContent | undefined;
  return role ? dashboardContent[role] : dashboardContent.store_manager;
});
</script>

<template>
  <div class="placeholder-page">
    <div class="hero">
      <p class="eyebrow">{{ content.eyebrow }}</p>
      <h1>{{ content.title }}</h1>
      <p>{{ content.lead }}</p>
    </div>
    <section class="shortcut-grid" aria-label="快捷功能">
      <RouterLink v-for="item in content.shortcuts" :key="item.to" class="shortcut" :to="item.to">
        <span class="shortcut__mark">{{ item.mark }}</span>
        <span
          ><strong>{{ item.title }}</strong
          ><small>{{ item.description }}</small></span
        >
        <span class="shortcut__arrow">→</span>
      </RouterLink>
    </section>
  </div>
</template>

<style scoped>
.placeholder-page {
  display: flex;
  flex-direction: column;
  padding: var(--space-8) var(--space-5);
  color: var(--color-text-secondary);
}
.hero {
  max-width: 720px;
  padding: var(--space-8) 0 var(--space-10);
}
.eyebrow {
  margin: 0 0 var(--space-3);
  font-size: var(--text-xs);
  font-weight: var(--font-semibold);
  letter-spacing: 0.16em;
  color: var(--color-brand);
}
.hero h1 {
  margin: 0 0 var(--space-3);
  font-size: clamp(var(--text-3xl), 5vw, 3.5rem);
  letter-spacing: -0.04em;
  color: var(--color-text-primary);
}
.hero p:last-child {
  margin: 0;
  font-size: var(--text-lg);
}
.shortcut-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-4);
}
.shortcut {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: center;
  gap: var(--space-3);
  min-height: 132px;
  padding: var(--space-5);
  color: var(--color-text-primary);
  text-decoration: none;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-xs);
}
.shortcut:hover {
  border-color: var(--color-primary-200);
  box-shadow: var(--shadow-md);
  transform: translateY(-2px);
}
.shortcut__mark {
  display: grid;
  width: 42px;
  height: 42px;
  place-items: center;
  color: var(--color-brand);
  background: var(--color-brand-light);
  border-radius: var(--radius-md);
}
.shortcut strong,
.shortcut small {
  display: block;
}
.shortcut small {
  margin-top: var(--space-1);
  color: var(--color-text-secondary);
}
.shortcut__arrow {
  color: var(--color-brand);
}
@media (max-width: 1000px) {
  .shortcut-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
@media (max-width: 600px) {
  .placeholder-page {
    padding: var(--space-5) 0;
  }
  .hero {
    padding-top: var(--space-4);
  }
  .shortcut-grid {
    grid-template-columns: 1fr;
  }
}
</style>
