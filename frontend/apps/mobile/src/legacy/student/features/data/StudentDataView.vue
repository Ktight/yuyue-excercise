<script setup lang="ts">
import { computed } from 'vue';
import { PhChartLineUp, PhFire, PhTarget, PhTrendUp } from '@phosphor-icons/vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import type { StudentMobileHome, StudentTrainingPlan } from '@api-adapter';

const props = defineProps<{
  home: StudentMobileHome | null;
  plans: StudentTrainingPlan[];
}>();
const emit = defineEmits<{ back: [] }>();
const monthLabel = new Intl.DateTimeFormat('zh-CN', { month: 'long' }).format(new Date());
const summary = computed(() => {
  if (!props.home || props.home.completedSessions === 0) {
    return { title: '等待第一条数据', detail: '完成课程并签到后，这里会形成真实趋势。' };
  }
  if (props.home.attendanceRate >= 90) {
    return { title: '训练节奏稳定', detail: `当前出勤率 ${props.home.attendanceRate}%` };
  }
  return { title: '继续保持训练', detail: `已累计完成 ${props.home.completedSessions} 节课` };
});
</script>

<template>
  <MobileTopBar title="练习数据" @back="emit('back')" />
  <div class="app-scroll content-with-nav data-page">
    <section class="data-hero">
      <small>{{ monthLabel }}练习表现</small><strong>{{ summary.title }}</strong>
      <span>{{ summary.detail }}</span>
    </section>
    <section class="data-metrics">
      <article>
        <PhFire :size="21" /><span>连续练习</span
        ><strong>{{ home?.currentStreakDays ?? 0 }} 天</strong>
      </article>
      <article>
        <PhTarget :size="21" /><span>目标完成</span
        ><strong>{{ plans[0]?.progressPercentage ?? 0 }}%</strong>
      </article>
      <article>
        <PhTrendUp :size="21" /><span>出勤率</span><strong>{{ home?.attendanceRate ?? 0 }}%</strong>
      </article>
      <article>
        <PhChartLineUp :size="21" /><span>累计课时</span
        ><strong>{{ home?.completedSessions ?? 0 }} 节</strong>
      </article>
    </section>
    <section class="progress-panel">
      <div class="section-heading">
        <div>
          <small>当前计划</small><strong>{{ plans[0]?.title || '暂无进行中的计划' }}</strong>
        </div>
        <span>{{ plans[0]?.progressPercentage ?? 0 }}%</span>
      </div>
      <div class="progress-track">
        <span :style="{ width: `${plans[0]?.progressPercentage ?? 0}%` }" />
      </div>
      <p>{{ plans[0]?.goalDescription || '教练创建训练计划后会在这里展示进度。' }}</p>
    </section>
    <section class="focus-panel">
      <div class="section-heading">
        <div>
          <small>训练重点</small><strong>{{ plans[0]?.title || '待制定' }}</strong>
        </div>
        <span>{{ plans[0]?.status || '暂无' }}</span>
      </div>
      <ul>
        <li v-for="tag in plans[0]?.focusTags ?? []" :key="tag">
          <span>{{ tag }}</span
          ><strong>进行中</strong>
        </li>
        <li v-if="!plans[0]?.focusTags.length"><span>暂无训练重点</span><strong>—</strong></li>
      </ul>
    </section>
  </div>
</template>
