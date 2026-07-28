<script setup lang="ts">
import { computed } from 'vue';
import { sessionSummary } from '@/shared/session';

const dashboardContent = {
  super_admin: {
    title: '平台总控台',
    lead: '关注企业增长、账号治理与全平台运营健康度。',
    context: '平台治理',
    metrics: [
      { label: '服务企业', value: '12', note: '本月新增 2 家' },
      { label: '运营门店', value: '38', note: '覆盖 6 个城市' },
      { label: '活跃账号', value: '286', note: '较上周 +8.4%' },
      { label: '平台待办', value: '3', note: '需处理权限与服务状态' },
    ],
    queue: ['审核新企业服务范围', '复核异常登录与权限变更', '检查跨组织运营健康度'],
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
    title: '企业运营台',
    lead: '统筹旗下门店、员工、课程与会员服务质量。',
    context: '企业经营',
    metrics: [
      { label: '旗下门店', value: '6', note: '5 家正常营业' },
      { label: '在岗教练', value: '24', note: '本周新增 2 人' },
      { label: '活跃学员', value: '328', note: '较上月 +6.8%' },
      { label: '跨店待协调', value: '5', note: '排课与场地冲突' },
    ],
    queue: ['协调跨门店教练资源', '复核会员服务到期情况', '查看本周课程交付质量'],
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
    title: '今日门店工作台',
    lead: '快速处理今日课程、预约、签到与学员服务。',
    context: '今日门店',
    metrics: [
      { label: '今日课程', value: '5', note: '下一节 10:00 开始' },
      { label: '到店学员', value: '28', note: '当前已签到 19 人' },
      { label: '待处理', value: '3', note: '签到与课后记录' },
      { label: '本月出勤率', value: '92%', note: '较上月 +2.3%' },
    ],
    queue: ['2 位会员将在 7 天内到期', '3 节课程尚未完成课后记录', '1 位新学员待分配教练'],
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
  <div class="workspace-page">
    <div class="hero">
      <div>
        <h1>{{ content.title }}</h1>
        <p>{{ content.lead }}</p>
      </div>
      <span class="hero__context">{{ content.context }}</span>
    </div>
    <section class="metric-grid" aria-label="工作台指标">
      <article v-for="metric in content.metrics" :key="metric.label" class="metric">
        <span>{{ metric.label }}</span>
        <strong>{{ metric.value }}</strong>
        <small>{{ metric.note }}</small>
      </article>
    </section>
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
    <section class="workspace-detail">
      <article class="today-panel">
        <header>
          <div>
            <p class="section-kicker">{{ content.context }}</p>
            <h2>优先处理事项</h2>
          </div>
          <RouterLink to="/admin/reminders">查看提醒 →</RouterLink>
        </header>
        <ol>
          <li v-for="(item, index) in content.queue" :key="item">
            <span>{{ String(index + 1).padStart(2, '0') }}</span>
            <strong>{{ item }}</strong>
            <RouterLink to="/admin/reminders">处理</RouterLink>
          </li>
        </ol>
      </article>
      <article class="health-panel">
        <p class="section-kicker">SERVICE HEALTH</p>
        <h2>经营健康度</h2>
        <div class="health-ring"><strong>良好</strong><span>86</span></div>
        <p>课程交付稳定，建议优先处理到期会员与未完成记录。</p>
        <RouterLink to="/admin/analytics">查看数据看板 →</RouterLink>
      </article>
    </section>
  </div>
</template>

<style scoped>
.workspace-page {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
  padding: var(--space-6) var(--space-5) var(--space-10);
  color: var(--color-text-secondary);
}
.hero {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-6);
  padding: var(--space-6) 0 var(--space-2);
}
.hero__context {
  padding: var(--space-2) var(--space-3);
  color: var(--role-accent);
  font-size: var(--text-xs);
  font-weight: var(--font-semibold);
  background: var(--role-accent-soft);
  border-radius: var(--radius-full);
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
.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-3);
}
.metric {
  display: grid;
  gap: var(--space-1);
  min-height: 126px;
  padding: var(--space-5);
  background:
    linear-gradient(180deg, var(--role-accent-soft), transparent 34px), rgba(255, 255, 255, 0.92);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-xs);
}
.metric span,
.metric small {
  color: var(--color-text-secondary);
}
.metric strong {
  margin: auto 0;
  color: var(--role-accent-strong);
  font-size: var(--text-3xl);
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
  min-height: 112px;
  padding: var(--space-5);
  color: var(--color-text-primary);
  text-decoration: none;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-xs);
}
.shortcut:hover {
  border-color: var(--role-accent);
  box-shadow: var(--shadow-md);
  transform: translateY(-2px);
}
.shortcut__mark {
  display: grid;
  width: 42px;
  height: 42px;
  place-items: center;
  color: var(--role-accent);
  background: var(--role-accent-soft);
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
  color: var(--role-accent);
}
.workspace-detail {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(260px, 0.8fr);
  gap: var(--space-4);
}
.today-panel,
.health-panel {
  padding: var(--space-5);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
.today-panel header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.today-panel h2,
.health-panel h2 {
  margin: 0;
  font-size: var(--text-lg);
}
.today-panel a,
.health-panel a {
  color: var(--role-accent);
  font-size: var(--text-sm);
  text-decoration: none;
}
.section-kicker {
  margin: 0 0 var(--space-1);
  color: var(--role-accent);
  font-size: 10px;
  font-weight: var(--font-bold);
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.today-panel ol {
  display: grid;
  gap: 0;
  padding: 0;
  margin: var(--space-4) 0 0;
  list-style: none;
}
.today-panel li {
  display: grid;
  grid-template-columns: 34px 1fr auto;
  gap: var(--space-3);
  align-items: center;
  padding: var(--space-3) 0;
  border-top: 1px solid var(--color-border-light);
}
.today-panel li span {
  color: var(--role-accent);
  font-size: var(--text-xs);
}
.health-panel {
  background: linear-gradient(145deg, var(--role-accent-soft), #fff 72%);
}
.health-ring {
  display: grid;
  width: 112px;
  height: 112px;
  place-content: center;
  margin: var(--space-4) 0;
  text-align: center;
  border: 10px solid color-mix(in srgb, var(--role-accent) 20%, white);
  border-top-color: var(--role-accent);
  border-radius: 50%;
}
.health-ring strong {
  font-size: var(--text-sm);
}
.health-ring span {
  color: var(--role-accent);
  font-size: var(--text-2xl);
}
@media (max-width: 1000px) {
  .metric-grid,
  .shortcut-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .workspace-detail {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 600px) {
  .workspace-page {
    padding: var(--space-4);
  }
  .hero {
    padding-top: var(--space-4);
  }
  .shortcut-grid {
    grid-template-columns: 1fr;
  }
  .hero {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
