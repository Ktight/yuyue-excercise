<script setup lang="ts">
import { computed } from 'vue';
import { AppCard } from '@/app/components';
import studentWelcomeArtwork from '@/app/assets/illustrations/student-welcome.webp';
import type { StudentHomeSummary } from '../model';

const props = defineProps<{ summary: StudentHomeSummary }>();

const formattedNextClass = computed(() =>
  props.summary.nextClass
    ? new Intl.DateTimeFormat('zh-CN', {
        month: 'long',
        day: 'numeric',
        weekday: 'short',
        hour: '2-digit',
        minute: '2-digit',
      }).format(new Date(props.summary.nextClass.startAt))
    : '',
);

const metrics = computed(() => [
  { label: '已完成课时', value: props.summary.completedSessions, unit: '节' },
  {
    label: '出勤率',
    value: Math.round(props.summary.attendanceRate * 100),
    unit: '%',
  },
  { label: '连续练习', value: props.summary.currentStreakDays, unit: '天' },
  { label: '进行中计划', value: props.summary.activePlanCount, unit: '个' },
]);
</script>

<template>
  <div class="student-home-dashboard">
    <section class="hero">
      <div class="hero__copy">
        <h1>你好，{{ summary.studentName }}</h1>
        <p>保持耐心，也保持热爱。每一次练习都算数。</p>
      </div>
      <img
        class="hero__illustration"
        :src="studentWelcomeArtwork"
        alt="晨光中进行侧伸展练习的瑜伽学员"
        width="720"
        height="1440"
      />
    </section>

    <section class="metrics" aria-label="训练概览">
      <AppCard v-for="metric in metrics" :key="metric.label">
        <span>{{ metric.label }}</span>
        <strong
          >{{ metric.value }}<small>{{ metric.unit }}</small></strong
        >
      </AppCard>
    </section>

    <section class="overview">
      <AppCard class="next-class">
        <p class="section-label">下一节课</p>
        <template v-if="summary.nextClass">
          <h2>{{ summary.nextClass.courseName }}</h2>
          <p class="accent">{{ formattedNextClass }}</p>
          <p>{{ summary.nextClass.trainerName }} · {{ summary.nextClass.roomName }}</p>
          <RouterLink to="/student/bookings">查看预约详情 →</RouterLink>
        </template>
        <template v-else>
          <h2>还没有预约课程</h2>
          <p>从适合自己的课程开始下一次练习。</p>
          <RouterLink to="/student/courses">发现课程 →</RouterLink>
        </template>
      </AppCard>

      <AppCard class="active-plan">
        <p class="section-label">当前训练计划</p>
        <template v-if="summary.activePlan">
          <h2>{{ summary.activePlan.title }}</h2>
          <div class="progress" :aria-label="`计划进度 ${summary.activePlan.progressPercentage}%`">
            <span :style="{ width: `${summary.activePlan.progressPercentage}%` }" />
          </div>
          <p>
            已完成 {{ summary.activePlan.completedSessionsCount }} 节 ·
            {{ summary.activePlan.progressPercentage }}%
          </p>
          <RouterLink :to="`/student/plans/${summary.activePlan.id}`">查看计划 →</RouterLink>
        </template>
        <template v-else>
          <h2>暂无进行中的计划</h2>
          <p>可以联系教练共同制定阶段目标。</p>
          <RouterLink to="/student/plans">查看全部计划 →</RouterLink>
        </template>
      </AppCard>
    </section>

    <AppCard v-if="summary.recentRecord" class="recent-record">
      <div>
        <p class="section-label">最近训练记录</p>
        <h2>{{ summary.recentRecord.theme }}</h2>
        <p>
          {{ summary.recentRecord.classDate }} · {{ summary.recentRecord.trainerName }} · 第
          {{ summary.recentRecord.sessionNumber }} 节
        </p>
      </div>
      <RouterLink :to="`/student/history/${summary.recentRecord.id}`">查看记录 →</RouterLink>
    </AppCard>

    <nav class="shortcuts" aria-label="学员快捷功能">
      <RouterLink to="/student/courses">发现课程</RouterLink>
      <RouterLink to="/student/history">训练历史</RouterLink>
      <RouterLink to="/student/feedback">我的反馈</RouterLink>
      <RouterLink to="/student/reports">阶段报告</RouterLink>
    </nav>
  </div>
</template>

<style scoped>
.student-home-dashboard {
  display: grid;
  gap: var(--space-5);
}
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  align-items: center;
  position: relative;
  overflow: hidden;
  padding: var(--space-8);
  color: var(--color-text-inverse);
  background:
    radial-gradient(circle at 88% 20%, rgba(255, 255, 255, 0.24), transparent 28%),
    linear-gradient(135deg, var(--color-primary-700), var(--color-primary-400));
  border-radius: var(--radius-2xl);
}
.hero > * {
  position: relative;
  z-index: 1;
}
.hero__illustration {
  width: 260px;
  height: 180px;
  max-width: 100%;
  justify-self: end;
  object-fit: cover;
  object-position: 50% 62%;
  border-radius: var(--radius-xl);
  opacity: 0.78;
}
.section-label {
  margin: 0 0 var(--space-2);
  font-size: var(--text-xs);
  font-weight: var(--font-semibold);
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.hero h1 {
  margin: 0;
  font-size: clamp(var(--text-3xl), 5vw, 2.75rem);
}
.hero p:last-child {
  margin-bottom: 0;
  opacity: 0.88;
}
.metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-3);
}
.metrics article {
  display: grid;
  gap: var(--space-2);
}
.metrics span {
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
}
.metrics strong {
  font-size: var(--text-2xl);
}
.metrics small {
  margin-left: 3px;
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
  font-weight: var(--font-normal);
}
.overview {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
}
.overview h2,
.recent-record h2 {
  margin: 0 0 var(--space-2);
}
.section-label {
  color: var(--color-brand);
}
.overview p,
.recent-record p {
  color: var(--color-text-secondary);
}
.overview a,
.recent-record a {
  color: var(--color-brand);
  font-weight: var(--font-semibold);
  text-decoration: none;
}
.accent {
  color: var(--color-brand) !important;
  font-weight: var(--font-semibold);
}
.progress {
  height: 8px;
  margin: var(--space-4) 0;
  overflow: hidden;
  background: var(--color-neutral-100);
  border-radius: var(--radius-full);
}
.progress span {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, var(--color-brand), var(--color-accent));
}
.recent-record {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
}
.shortcuts {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-3);
}
.shortcuts a {
  padding: var(--space-4);
  color: var(--color-text-primary);
  text-align: center;
  text-decoration: none;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
@media (max-width: 720px) {
  .metrics,
  .shortcuts {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .overview {
    grid-template-columns: 1fr;
  }
  .hero {
    grid-template-columns: minmax(0, 1.1fr) minmax(132px, 0.9fr);
    min-height: 210px;
    padding: 28px 20px 22px;
    color: var(--color-text-primary);
    background: linear-gradient(145deg, #fff 20%, #fffaf7);
    border-radius: 0;
    text-align: left;
  }
  .hero__illustration {
    width: 150px;
    height: 180px;
    max-width: 100%;
    object-position: 50% 57%;
    border-radius: 72px 72px 16px 16px;
    opacity: 1;
  }
  .hero h1 {
    font-size: 27px;
    line-height: 1.2;
    color: var(--color-text-primary);
  }
  .hero p:last-child {
    max-width: 190px;
    margin-top: 12px;
    font-size: 13px;
    line-height: 1.7;
    color: var(--color-text-secondary);
  }
  .student-home-dashboard {
    gap: 12px;
    padding-bottom: 12px;
  }
  .metrics {
    order: 3;
    gap: 10px;
    padding: 0 16px;
  }
  .metrics article {
    min-height: 92px;
    padding: 15px;
    border-color: #eee9e4;
    box-shadow: none;
  }
  .metrics strong {
    font-size: 24px;
  }
  .overview {
    order: 2;
  }
  .next-class {
    position: relative;
    overflow: hidden;
    color: #fff;
    background: linear-gradient(135deg, #bd3607, #e35a1d);
    border: 0;
  }
  .next-class::after {
    content: '下一次练习';
    position: absolute;
    top: 18px;
    right: -25px;
    padding: 5px 30px;
    color: rgba(255, 255, 255, 0.8);
    font-size: 9px;
    letter-spacing: 0.08em;
    border: 1px solid rgba(255, 255, 255, 0.24);
    transform: rotate(38deg);
  }
  .next-class .section-label,
  .next-class p,
  .next-class a {
    color: #fff !important;
  }
  .next-class .accent {
    display: inline-block;
    padding: 4px 8px;
    color: #bd3607 !important;
    background: #fff;
    border-radius: 999px;
  }
  .active-plan {
    border-color: #eee9e4;
    box-shadow: none;
  }
  .recent-record {
    order: 4;
  }
  .shortcuts {
    order: 5;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
  }
  .shortcuts a {
    padding: 12px 4px;
    font-size: 11px;
    border-color: #eee9e4;
  }
  .overview,
  .recent-record,
  .shortcuts {
    margin-right: 16px;
    margin-left: 16px;
  }
  .recent-record {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
