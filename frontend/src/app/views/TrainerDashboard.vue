<script setup lang="ts">
import trainerWorkbenchArtwork from '@/app/assets/illustrations/trainer-workbench.webp';

const workstream = [
  {
    title: '查看课程安排',
    note: '确认时间、场地与预约学员',
    to: '/trainer/schedules',
    action: '开始备课',
  },
  {
    title: '完成签到考勤',
    note: '课程开始前核对到课情况',
    to: '/trainer/attendance',
    action: '处理考勤',
  },
  {
    title: '记录课后表现',
    note: '沉淀本节反馈与训练建议',
    to: '/trainer/class-records',
    action: '填写记录',
  },
];

const secondaryLinks = [
  { title: '我的学员', note: '档案、会员与身体评估', to: '/trainer/students' },
  { title: '训练规划', note: '查看学员阶段训练计划', to: '/trainer/training-plans' },
  { title: '阶段报告', note: '回顾训练成果与反馈', to: '/trainer/reports' },
];
</script>

<template>
  <div class="trainer-workbench">
    <section class="coach-hero">
      <div class="coach-hero__copy">
        <span class="coach-hero__status">今日授课工作台</span>
        <h1>上午好，教练</h1>
        <p>从课程准备开始，专注每一位学员的训练质量。</p>
        <RouterLink to="/trainer/schedules">查看今日课程</RouterLink>
      </div>
      <img
        :src="trainerWorkbenchArtwork"
        alt="正在整理瑜伽垫和辅具的教练"
        width="720"
        height="1440"
      />
    </section>

    <section class="workstream" aria-labelledby="workstream-title">
      <header>
        <h2 id="workstream-title">今日工作流</h2>
        <p>按授课顺序完成，避免遗漏签到与课后记录。</p>
      </header>
      <ol>
        <li v-for="(item, index) in workstream" :key="item.to">
          <span class="workstream__index">{{ index + 1 }}</span>
          <div>
            <strong>{{ item.title }}</strong>
            <small>{{ item.note }}</small>
          </div>
          <RouterLink :to="item.to">{{ item.action }} →</RouterLink>
        </li>
      </ol>
    </section>

    <nav class="secondary-links" aria-label="教练常用功能">
      <RouterLink v-for="item in secondaryLinks" :key="item.to" :to="item.to">
        <span>
          <strong>{{ item.title }}</strong>
          <small>{{ item.note }}</small>
        </span>
        <span aria-hidden="true">→</span>
      </RouterLink>
    </nav>
  </div>
</template>

<style scoped>
.trainer-workbench {
  display: grid;
  gap: var(--space-6);
  max-width: 1040px;
  margin: 0 auto;
  padding: var(--space-8) var(--space-5) var(--space-12);
}
.coach-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(260px, 0.85fr);
  min-height: 390px;
  overflow: hidden;
  color: #f7fffc;
  background: #173f38;
  border-radius: var(--radius-2xl);
  box-shadow: 0 22px 48px rgba(23, 63, 56, 0.18);
}
.coach-hero__copy {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  padding: clamp(32px, 6vw, 72px);
}
.coach-hero__status {
  display: inline-flex;
  align-items: center;
  min-height: 32px;
  padding: 0 var(--space-3);
  margin-bottom: var(--space-5);
  color: #173f38;
  font-size: var(--text-xs);
  font-weight: var(--font-semibold);
  background: #d9f2e8;
  border-radius: var(--radius-full);
}
.coach-hero h1 {
  margin: 0 0 var(--space-3);
  color: #fff;
  font-size: clamp(2.5rem, 5vw, 4rem);
  letter-spacing: -0.03em;
}
.coach-hero p {
  max-width: 30rem;
  margin: 0 0 var(--space-6);
  color: #c9ddd6;
}
.coach-hero a {
  display: inline-flex;
  min-height: 48px;
  align-items: center;
  padding: 0 var(--space-5);
  color: #173f38;
  font-weight: var(--font-semibold);
  text-decoration: none;
  background: #fff;
  border-radius: var(--radius-md);
}
.coach-hero img {
  width: 100%;
  height: 100%;
  min-height: 390px;
  object-fit: cover;
  object-position: 50% 64%;
}
.workstream {
  display: grid;
  grid-template-columns: minmax(210px, 0.42fr) minmax(0, 1fr);
  gap: var(--space-8);
  padding: var(--space-6) 0;
}
.workstream header h2 {
  margin: 0 0 var(--space-2);
  color: var(--color-text-primary);
}
.workstream header p {
  margin: 0;
  color: var(--color-text-secondary);
}
.workstream ol {
  padding: 0;
  margin: 0;
  list-style: none;
  border-top: 1px solid var(--color-border);
}
.workstream li {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr) auto;
  gap: var(--space-3);
  align-items: center;
  min-height: 82px;
  border-bottom: 1px solid var(--color-border);
}
.workstream__index {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  color: var(--color-brand);
  font-size: var(--text-xs);
  font-weight: var(--font-bold);
  background: var(--color-brand-light);
  border-radius: 50%;
}
.workstream li div {
  display: grid;
  gap: 2px;
}
.workstream small {
  color: var(--color-text-secondary);
}
.workstream li a {
  color: var(--color-brand);
  font-size: var(--text-sm);
  font-weight: var(--font-semibold);
  text-decoration: none;
}
.secondary-links {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}
.secondary-links a {
  display: flex;
  min-width: 0;
  min-height: 104px;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-5);
  color: var(--color-text-primary);
  text-decoration: none;
}
.secondary-links a + a {
  border-left: 1px solid var(--color-border);
}
.secondary-links a > span:first-child {
  display: grid;
  gap: var(--space-1);
}
.secondary-links small {
  color: var(--color-text-secondary);
}
.secondary-links a > span:last-child {
  color: var(--color-brand);
}
@media (max-width: 640px) {
  .trainer-workbench {
    gap: 20px;
    padding: 16px 16px 28px;
  }
  .coach-hero {
    grid-template-columns: minmax(0, 1.08fr) minmax(124px, 0.92fr);
    min-height: 258px;
    border-radius: var(--radius-xl);
    box-shadow: none;
  }
  .coach-hero__copy {
    padding: 24px 0 24px 20px;
  }
  .coach-hero__status {
    min-height: 28px;
    margin-bottom: 18px;
    font-size: 11px;
  }
  .coach-hero h1 {
    margin-bottom: 10px;
    font-size: 28px;
    line-height: 1.15;
  }
  .coach-hero p {
    margin-bottom: 18px;
    font-size: 13px;
    line-height: 1.65;
  }
  .coach-hero a {
    min-height: 44px;
    padding: 0 16px;
    font-size: 13px;
  }
  .coach-hero img {
    min-height: 258px;
    object-position: 50% 58%;
  }
  .workstream {
    grid-template-columns: 1fr;
    gap: 12px;
    padding: 0;
  }
  .workstream header p {
    font-size: 13px;
  }
  .workstream li {
    grid-template-columns: 32px minmax(0, 1fr) auto;
    min-height: 76px;
  }
  .workstream li a {
    min-height: 44px;
    align-content: center;
  }
  .secondary-links {
    grid-template-columns: 1fr;
  }
  .secondary-links a {
    min-height: 76px;
    padding: 16px 0;
  }
  .secondary-links a + a {
    border-top: 1px solid var(--color-border);
    border-left: 0;
  }
}
</style>
