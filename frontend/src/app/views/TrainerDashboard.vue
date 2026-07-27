<script setup lang="ts">
const shortcuts = [
  { title: '我的学员', note: '档案、会员与身体评估', to: '/trainer/students' },
  { title: '课程安排', note: '查看并维护我的排课', to: '/trainer/schedules' },
  { title: '签到考勤', note: '处理本节课程出勤', to: '/trainer/attendance' },
];
</script>

<template>
  <div class="placeholder-page">
    <section class="coach-hero">
      <div class="hero-art" aria-hidden="true"><span>瑜</span></div>
      <div>
        <p class="eyebrow">TODAY'S COACHING</p>
        <h1>上午好，教练</h1>
        <p class="lead">从今日课程开始，专注每一位学员的训练质量。</p>
      </div>
    </section>
    <section class="focus-strip" aria-label="今日工作重点">
      <span><strong>第一步</strong> 查看今日课程</span>
      <span><strong>第二步</strong> 完成签到考勤</span>
      <span><strong>第三步</strong> 记录课后表现</span>
    </section>
    <nav class="shortcuts" aria-label="训练师快捷功能">
      <RouterLink v-for="item in shortcuts" :key="item.to" :to="item.to">
        <strong>{{ item.title }}</strong
        ><small>{{ item.note }}</small
        ><span>进入 →</span>
      </RouterLink>
    </nav>
  </div>
</template>

<style scoped>
.placeholder-page {
  display: flex;
  flex-direction: column;
  position: relative;
  max-width: 960px;
  margin: 0 auto;
  padding: var(--space-12) var(--space-5);
  color: var(--color-text-secondary);
}
.coach-hero {
  display: flex;
  align-items: center;
  gap: var(--space-8);
  margin-bottom: var(--space-8);
  padding: var(--space-8);
  color: #f7fffc;
  background: linear-gradient(135deg, #173f38, #2d7569);
  border-radius: var(--radius-2xl);
  box-shadow: 0 18px 44px rgba(23, 63, 56, 0.18);
}
.eyebrow {
  margin: 0 0 var(--space-2);
  color: #bde8da;
  font-size: var(--text-xs);
  letter-spacing: 0.15em;
}
.placeholder-page h1 {
  margin: 0 0 var(--space-2);
  font-size: clamp(var(--text-3xl), 7vw, 3.25rem);
  color: #fff;
}
.lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.78);
}
.hero-art {
  display: grid;
  width: 120px;
  height: 120px;
  place-items: center;
  flex: 0 0 auto;
  margin-bottom: 0;
  color: #173f38;
  background: #d9f2e8;
  border: 1px solid rgba(255, 255, 255, 0.4);
  border-radius: 50%;
}
.focus-strip {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-3);
  margin-bottom: var(--space-6);
}
.focus-strip span {
  display: grid;
  gap: 2px;
  padding: var(--space-4);
  color: var(--color-text-secondary);
  background: rgba(255, 255, 255, 0.75);
  border: 1px solid #d9e8e2;
  border-radius: var(--radius-md);
}
.focus-strip strong {
  color: #247b72;
  font-size: var(--text-xs);
}
.hero-art span {
  font-family: Georgia, serif;
  font-size: var(--text-4xl);
}
.shortcuts {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-4);
}
.shortcuts a {
  display: grid;
  gap: var(--space-2);
  padding: var(--space-5);
  color: var(--color-text-primary);
  text-decoration: none;
  background: var(--color-surface);
  border: 1px solid #d9e8e2;
  border-radius: var(--radius-card);
}
.shortcuts small {
  color: var(--color-text-secondary);
}
.shortcuts span {
  color: #247b72;
  font-size: var(--text-sm);
}
@media (max-width: 640px) {
  .placeholder-page {
    padding: var(--space-8) var(--space-5);
  }
  .coach-hero {
    display: grid;
    gap: var(--space-5);
    padding: var(--space-6);
  }
  .hero-art {
    width: 96px;
    height: 96px;
  }
  .shortcuts {
    grid-template-columns: 1fr;
  }
  .focus-strip {
    grid-template-columns: 1fr;
  }
}
</style>
