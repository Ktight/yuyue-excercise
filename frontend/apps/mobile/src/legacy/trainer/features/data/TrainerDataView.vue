<script setup lang="ts">
import { computed } from 'vue';
import { PhChartLineUp, PhStar, PhTrendUp, PhUsersThree } from '@phosphor-icons/vue';
import type { MobileAttendance } from '@api-adapter';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import type { TrainerCourse, TrainerRecord } from '../../model';

const props = defineProps<{
  courses: TrainerCourse[];
  records: TrainerRecord[];
  studentCount: number;
  attendances: MobileAttendance[];
}>();
const emit = defineEmits<{ back: [] }>();
const monthLabel = new Intl.DateTimeFormat('zh-CN', { month: 'long' }).format(new Date());
const completedRecords = computed(
  () => props.records.filter((record) => record.tone === 'done').length,
);
const pendingRecords = computed(
  () => props.records.filter((record) => record.tone === 'pending').length,
);
const recordCompletionRate = computed(() =>
  props.records.length ? Math.round((completedRecords.value / props.records.length) * 100) : 0,
);
const attendanceRate = computed(() => {
  if (!props.attendances.length) return null;
  const attended = props.attendances.filter((item) => ['present', 'late'].includes(item.status));
  return Math.round((attended.length / props.attendances.length) * 100);
});
</script>

<template>
  <MobileTopBar title="教学数据" @back="emit('back')" />
  <div class="app-scroll content-with-nav data-page">
    <section class="data-hero trainer-data-hero">
      <small>{{ monthLabel }}教学概览</small
      ><strong>{{ completedRecords ? '课堂记录持续沉淀' : '等待课堂记录' }}</strong
      ><span>数据来自当前账号可见的课表、考勤和课堂记录</span>
    </section>
    <section class="data-metrics">
      <article>
        <PhChartLineUp :size="21" /><span>完成记录</span><strong>{{ completedRecords }} 节</strong>
      </article>
      <article>
        <PhUsersThree :size="21" /><span>负责学员</span><strong>{{ studentCount }} 人</strong>
      </article>
      <article>
        <PhTrendUp :size="21" /><span>当前到课率</span
        ><strong>{{ attendanceRate === null ? '—' : `${attendanceRate}%` }}</strong>
      </article>
      <article><PhStar :size="21" /><span>学员评分</span><strong>—</strong></article>
    </section>
    <section class="progress-panel">
      <div class="section-heading">
        <div>
          <small>课堂记录完整度</small
          ><strong>完成 {{ completedRecords }} / {{ records.length }} 节</strong>
        </div>
        <span>{{ recordCompletionRate }}%</span>
      </div>
      <div class="progress-track"><span :style="{ width: `${recordCompletionRate}%` }" /></div>
      <p>
        {{ pendingRecords ? `还有 ${pendingRecords} 条课堂记录待填写。` : '当前没有待填写记录。' }}
      </p>
    </section>
    <section class="focus-panel">
      <div class="section-heading">
        <div><small>当前工作量</small><strong>课表与课后记录</strong></div>
      </div>
      <ul>
        <li>
          <span>可见排课</span><strong>{{ courses.length }} 节</strong>
        </li>
        <li>
          <span>已完成记录</span><strong>{{ completedRecords }} 节</strong>
        </li>
        <li>
          <span>待填写记录</span><strong>{{ pendingRecords }} 节</strong>
        </li>
      </ul>
    </section>
  </div>
</template>
